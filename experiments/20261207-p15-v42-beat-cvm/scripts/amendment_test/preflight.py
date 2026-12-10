"""Nine mandatory task-agnostic compiler/render invariants. CPU SwiftShader
only; exact actual PNGs and ID-mask receipts, no benchmark prompts or GPU."""
from common import *
from ir_v42 import *
from v42_runner import V4Server,browser,run
from playwright.sync_api import sync_playwright
import base64,copy,io,hashlib,statistics
import numpy as np
from PIL import Image,ImageDraw
OUT=X/"artifacts/cpu_preflight_v42_candidate";FIG=X/"artifacts/figures/cpu_preflight_v42_candidate"
def record(name,**z):return {"test":name,"status":"PASS",**z}
def scene(free=False):
    inv={"entities":[{"id":"a","label":"round demonstrator","role":"hero","shape":"sphere","size":[1,1,1],"color":"black"},{"id":"b","label":"upright demonstrator","role":"hero","shape":"box","size":[.8,1.2,.8],"color":"silver"}],"requirements":[{"id":"move","kind":"motion","subjects":["a"],"description":"round demonstrator moves right","direction":"right","signal":"translate"},{"id":"still","kind":"hold","subjects":["b"],"description":"upright demonstrator remains stationary"}]}
    y=2.4 if free else .5;sup="free" if free else "ground"
    pl={"placements":[{"id":"a","pos":[-2,y,0],"support":sup},{"id":"b","pos":[0,y+.1,-1.6],"support":sup}],"tracks":[{"id":"a","keys":[{"t":0,"pos":[-2,y,0]},{"t":5.16,"pos":[2,y,0]}]}],"layout":[],"events":[{"id":"move","kind":"motion","subjects":["a"],"actors":["a"],"requirement":"move","start":0,"end":5.16,"direction":"right","signal":"translate","after":"none"},{"id":"still","kind":"hold","subjects":["b"],"requirement":"still","start":0,"end":5.16}],"camera":{"intent":"fixed","view":"front"},"environment":{"ground":True,"background":"gray","ground_color":"tan"}}
    return inv,pl
def render(ir,meta,label,*,fit=True):
    s=V4Server()
    try:
        with sync_playwright() as pw:
            b,p,es=browser(pw,s)
            try:
                c=p.evaluate("i=>BAM.compile(i)",ir);assert c["ok"],c
                ft=p.evaluate("i=>BAM4.fit(i)",meta["camera_intent"]) if fit else None
                p.evaluate("BAM4.initEvents()")
                sc=p.evaluate("BAM42Probe.scene()")
                bbox=[]
                for x in ([3,2,.05],[3,.05,2],[.05,2,3],[1,1,1]):
                    try:bbox.append({"size":x,"extent":p.evaluate("s=>BAM42Probe.bounds(s)",x)})
                    except Exception as ex:bbox.append({"size":x,"error":str(ex)[:200]})
                indices=[0,62,123];res=p.evaluate("fs=>BAM4.qa(fs)",indices);images=[];masks=[]
                for f,z in zip(indices,res):
                    assert z["qa"]["pose_equal"] and z["qa"]["id_mask_equal"]
                    x=base64.b64decode(z["png"]);(FIG/f"{label}_f{f:03d}.png").write_bytes(x)
                    images.append(np.array(Image.open(io.BytesIO(x)).convert("RGB")))
                    m=np.asarray(p.evaluate("f=>BAM42Probe.mask(f)",f),np.uint8).reshape(HEIGHT//2,WIDTH//2,4)
                    masks.append(m)
                assert not es,es
                return sc,ft,bbox,np.stack(images),np.stack(masks),[z["qa"] for z in res]
            finally:b.close()
    finally:s.close()
def mask_full(m):
    return np.repeat(np.repeat(np.any(m[:,::-1,:,:3]!=0,axis=3),2,axis=1),2,axis=2)
def pair_fig(label,images):
    w=420;h=238;im=Image.new("RGB",(w*len(images),h+34),"#eef3f8");d=ImageDraw.Draw(im)
    for i,(name,img) in enumerate(images):
        a=Image.fromarray(img);a.thumbnail((w,h));im.paste(a,(i*w,0));d.text((i*w+8,h+8),name,fill="#18344a")
    im.save(FIG/(label+".png"))
def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    OUT.mkdir(parents=True,exist_ok=True);FIG.mkdir(parents=True,exist_ok=True)
    tests=[];inv,pl=scene()
    ir,meta=lower(inv,pl);assert pl["events"][0]["after"]=="none" and "after" not in meta["events"][0]
    for sentinel in ("none","null","",None):
        q=copy.deepcopy(pl);q["events"][0]["after"]=sentinel;_,mm=lower(inv,q);assert "after" not in mm["events"][0]
    q=copy.deepcopy(pl);q["events"].append({**q["events"][1],"id":"none"});c,_=temporal(q,inv);assert c["events"][0]["after"]=="none"
    tests.append(record("1_optional_temporal_predecessor",absence_variants=["none","null","",None],real_named_event_preserved=True))
    ghost=copy.deepcopy(inv);ghost["entities"].append({"id":"unused","label":"unbound generic body","role":"hero","shape":"box","size":[1,1,1]})
    try:lower(ghost,pl);raise AssertionError("unbound actor accepted")
    except CompilerError as e:assert e.diagnostic["code"]=="unbound_foreground_actor";tests.append(record("2_unbound_foreground_ghost",diagnostic=e.diagnostic))
    amb=copy.deepcopy(inv);amb["entities"][0]["shape"]="plane"
    try:lower(amb,pl);raise AssertionError("isotropic plane accepted")
    except CompilerError as e:assert e.diagnostic["code"]=="ambiguous_planarity";tests.append(record("3_ambiguous_plane",diagnostic=e.diagnostic))
    c=copy.deepcopy(inv);c["entities"][0].update(shape="container",size=[2,2,2]);c["entities"][1].update(shape="sphere",size=[.3,.3,.3]);cp=copy.deepcopy(pl)
    cp["placements"]=[{"id":"a","pos":[0,1,0],"support":"ground"},{"id":"b","pos":[0,1,0],"support":"free"}];cp["tracks"]=[]
    try:lower(c,cp);raise AssertionError("destructive layout unreported")
    except CompilerError as e:
        assert e.diagnostic["code"]=="ambiguous_containment_changed"
        cp["placements"][1]["inside"]="a";x,_=lower(c,cp);a,b=x["objects"];assert abs(a["pos"][0]-b["pos"][0])<1e-8 and abs(a["pos"][2]-b["pos"][2])<1e-8
        tests.append(record("4_containment_contract",diagnostic=e.diagnostic,explicit_inside_positions=[a["pos"],b["pos"]]))
    # Add a visual-only prop to exercise foreground texture filtering without
    # contaminating the lateral-motion geometry used for the border test.
    ti=copy.deepcopy(inv);tp=copy.deepcopy(pl);ti["entities"].append({"id":"panel","label":"rear panel","role":"prop","shape":"plane","size":[1.1,.9,.04],"color":"gray"})
    tp["placements"].append({"id":"panel","pos":[0,1.5,-2.1],"support":"free"})
    tir,tm=lower(ti,tp)
    sc,ft,bounds,pics,masks,qa=render(tir,tm,"grounded_panel")
    assert np.allclose(bounds[0]["extent"],[3,2,0],atol=1e-6) and np.allclose(bounds[1]["extent"],[3,0,2],atol=1e-6) and np.allclose(bounds[2]["extent"],[0,2,3],atol=1e-6) and "error" in bounds[3]
    tests.append(record("5_actual_three_axis_plane_extent",extents=bounds))
    assert all(z["texture"]==(z["role"] in ("hero","group_part")) for z in sc["materials"])
    assert sc["hasRGBFloor"] and sc["floor"]["reference"]=="finite neutral panel seams" and all(x["id_mask_equal"] and x["pose_equal"] for x in qa)
    tests.append(record("6_foreground_only_microtexture",materials=sc["materials"],floor=sc["floor"],same_pose_id_masks=True,mask_hashes=[hashlib.sha256(m.tobytes()).hexdigest() for m in masks]))
    ai,ap=scene(True);ar,am=lower(ai,ap);assert not ar["environment"]["ground"]
    asc,af,ab,aim,ams,aq=render(ar,am,"airborne")
    assert not asc["hasGround"] and not asc["hasRGBFloor"] and asc["bg"]=="d4d8dc"
    sky=np.array([212,216,220],np.uint8);bg=~mask_full(ams);err=np.abs(aim.astype(int)-sky.astype(int)).max(3);ratio=float((err[bg]<=1).mean())
    assert ratio>.995,(ratio,asc)
    tests.append(record("7_airborne_ground_disabled",hasGround=asc["hasGround"],neutral_rgb=sky.tolist(),background_exact_fraction=ratio,environment=am["environment_audit"]))
    # Actual unoccluded background common to all frames in fixed-camera
    # grounded scene; measure upper sky, lower reference gradients and corners.
    gs,gf,gb,gim,gms,gqa=render(ir,meta,"grounded_translation")
    assert gs["hasGround"] and gs["hasRGBFloor"]
    common=(~mask_full(gms)).all(0)
    # Erode foreground boundaries so anti-aliasing cannot fake floor features.
    for _ in range(3):
        a=common.copy();common[1:-1,1:-1]&=a[:-2,1:-1]&a[2:,1:-1]&a[1:-1,:-2]&a[1:-1,2:]
    e=np.abs(gim[0].astype(int)-sky.astype(int)).max(2)
    top=common.copy();top[HEIGHT//3:]=False
    upper_ratio=float((e[top]<=1).mean());assert upper_ratio>.995,(upper_ratio,gs)
    lower_mask=common.copy();lower_mask[:HEIGHT//2]=False;floor=lower_mask&(e>2)
    assert floor.sum()>5000,(floor.sum(),gs)
    static=float(np.max(np.abs(gim.astype(int)-gim[0].astype(int)),axis=(0,3))[common].mean())
    assert static<.1,static
    gray=gim[0].astype(float).mean(2)
    # Low-contrast static corner response on the interior floor (excluding
    # the sky/floor boundary and actor edges).
    # Pure NumPy Harris response, deterministic non-maximum suppression;
    # avoid adding packages to the frozen cvm environment.
    fm=floor.copy()
    for _ in range(3):
        z=fm.copy();fm[1:-1,1:-1]&=z[:-2,1:-1]&z[2:,1:-1]&z[1:-1,:-2]&z[1:-1,2:]
    dx=np.zeros_like(gray);dy=np.zeros_like(gray)
    dx[:,1:-1]=(gray[:,2:]-gray[:,:-2])/2;dy[1:-1]=(gray[2:]-gray[:-2])/2
    def box5(a):
        p=np.pad(a,2,mode="edge");q=np.pad(p,((1,0),(1,0))).cumsum(0).cumsum(1)
        return q[5:,5:]-q[:-5,5:]-q[5:,:-5]+q[:-5,:-5]
    xx=box5(dx*dx);yy=box5(dy*dy);xy=box5(dx*dy)
    response=xx*yy-xy*xy-.04*(xx+yy)**2
    response[~fm]=0
    threshold=max(1.e-6,float(response.max())*.003);n=0
    while n<200:
        k=int(response.argmax());y,x=divmod(k,WIDTH)
        if response[y,x]<threshold:break
        n+=1
        response[max(0,y-12):y+13,max(0,x-12):x+13]=0
    grad=np.abs(np.diff(gray,axis=1))[floor[:,1:]&floor[:,:-1]]
    spread=float(np.percentile(gray[floor],99)-np.percentile(gray[floor],1))
    assert n>=8 and float((grad>1).mean())>.001 and spread<42,(n,spread,float((grad>1).mean()))
    tests.append(record("8_grounded_static_lower_reference",upper_neutral_fraction=upper_ratio,common_background_mean_max_rgb_change=static,floor_pixels=int(floor.sum()),corner_features=n,lower_gradient_gt1_fraction=float((grad>1).mean()),floor_luma_spread_p01_p99=spread,reference_geometry=gs["floor"],cotracker_downstream_guarantee=False))
    # Run the actual compiler+dual+extended validator against the synthetic
    # moving two-actor trajectory. Use every frame, not just claimed margins.
    z=run(inv,pl,OUT/"trajectory_validation")
    assert z["compile_ok"] and z["status"]=="PASS",z.get("error")
    bm=z["border_margins"];assert len(bm)==2 and min(x["border_margin"] for x in bm)>=.08,bm
    assert all(x["min_diam_px"]>=48 for x in z["spatial"] if x["expected_frames"]),z["spatial"]
    dm=z["directional_measures"];assert dm and all(min(x["raw_signed_px"],x["signed_px"])>=x["direction_min_px"] for x in dm),dm
    tests.append(record("9_trajectory_border_076",measured_margins=bm,all_frame_count=124,spatial=z["spatial"],directional=dm,semantic_palette=meta["palette"],fixed_camera=True))
    pair_fig("airborne_vs_grounded_same_generic_actors",[("Airborne: neutral backdrop, no ground",aim[1]),("Grounded: finite lower seams",gim[1])])
    pair_fig("trajectory_start_mid_end",[("Start / border verified",gim[0]),("Middle / border verified",gim[1]),("End / border verified",gim[2])])
    # Preserve required semantic colors as achromatic shades (no neon).
    assert meta["palette"]["a"]=="black" and meta["palette"]["b"] in ("silver","gray","white","black","cream")
    # Explicit unknown shape still fails closed.
    u=copy.deepcopy(inv);u["entities"][0]["shape"]="invented_asset"
    try:lower(u,pl);raise AssertionError("unknown shape accepted")
    except ValueError:pass
    mis=copy.deepcopy(pl);mis["events"][0]["frame_exit"]=True
    _,mm=lower(inv,mis);assert not mm["permitted_frame_exits"] and any(e["code"]=="ignored_unsubstantiated_frame_exit" for e in mm["contract_issues"])
    # Valid explicit exit remains allowed; the false claim never changes
    # camera fit or the actual geometry of otherwise valid states.
    vi=copy.deepcopy(inv);vp=copy.deepcopy(pl);vi["requirements"].append({"id":"exit","kind":"disappear","subjects":["a"],"description":"round demonstrator leaves the frame"})
    vp["events"].append({"id":"exit","kind":"disappear","subjects":["a"],"requirement":"exit","start":4,"end":5.16,"frame_exit":True})
    _,vm=lower(vi,vp);assert vm["permitted_frame_exits"][0]["event"]=="exit"
    result={"status":"PASS","gpu_used":False,"mandatory_tests":len(tests),"tests":tests,"extra_regressions":{"achromatic_semantic_color":True,"unknown_shape_rejected":True,"unsubstantiated_exit_does_not_bypass_border":True,"real_declared_exit_preserved":True},"compiler_sha256":sha(Path(__file__).parent/"ir_v42.py"),"runtime_sha256":sha(X/"scripts/bam4d_v42_runtime.js"),"prompt_sha256":sha(X/"scripts/v42_prompts.py"),"at":now()}
    write(X/"reports/cpu_preflight_v42_candidate.json",result);print("P15 mandatory CPU",[(x["test"],x["status"]) for x in tests],flush=True)
if __name__=="__main__":main()
