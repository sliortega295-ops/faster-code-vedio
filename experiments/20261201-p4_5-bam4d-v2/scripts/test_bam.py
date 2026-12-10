"""Focused synthetic v2 regression checks; no Pilot scenes, prompts or scores."""
from common import *
import copy,concurrent.futures
def entity(id,role="hero",size=(.8,.8,.8),pos=(0,.4,0),color="red",typ="box",**kw):
 return {"id":id,"label":id,"type":typ,"size":list(size),"pos":list(pos),"color_id":color,"role":role,**kw}
def hold(ids,start=0,end=5.167):
 return {"id":"hold","type":"hold","subjects":ids,"start_sec":start,"end_sec":end}
def scene(objs,ev=None,ground=True,span=5,cam=None):
 return {"version":"bam4d-2","duration_sec":5.167,"environment":{"ground":ground,"ground_y":0,"ground_color":"tan","background":"gray"},"objects":objs,
 "camera":cam or {"mode":"orthographic","span":span,"pos":[0,2.5,7],"target":[0,.7,0]},"events":ev or [hold([objs[0]["id"]])]}
# Group union passes where all individually would fail. Grounding is automatic.
dots=[entity("part"+str(i),"group_part",(.16,.16,.16),(-1+.4*i,1.6,0),"red","sphere",group_id="aggregate",grounded=True) for i in range(6)]
union=scene(copy.deepcopy(dots),[hold([x["id"] for x in dots])])
single=copy.deepcopy(union)
for o in single["objects"]:o["role"]="hero";o.pop("group_id")
# Overlapping members share pixels; summing individual areas would falsely pass.
overlap_parts=[entity("bit"+str(i),"group_part",(.18,.18,.18),(0,.5,0),"blue","sphere",group_id="same",support="free",non_solid="effect",collision="none") for i in range(5)]
overlap_union=scene(overlap_parts,[hold([x["id"] for x in overlap_parts])],False)
# A portal/context prop can be tiny or out of the view; the tracked subject remains required.
props=scene([entity("main",grounded=True,pos=(0,2.5,0)),entity("outside","prop_or_portal",(.015,.015,.015),(30,1,0),"cyan")])
# Moving support with an offset/rotated child's AABB; bottom snaps to actual top.
rest=scene([entity("stage","prop_or_portal",(3,.5,2),(0,.25,0),"cream",keyframes=[{"t_sec":4,"pos":[0,1,0]}]),
 entity("actor",size=(.75,.5,.75),pos=(0,4,0),rot=[0,0,20],rest_on="stage")],[hold(["actor","stage"])])
# Two noncontact bodies: 20% depth is allowed; 50% is not.
shallow=scene([entity("a",size=(.8,.8,.8),pos=(-.32,.4,0),grounded=True),entity("b",size=(.8,.8,.8),pos=(.32,.4,0),color="blue",grounded=True)],[hold(["a","b"])])
deep=copy.deepcopy(shallow);deep["objects"][0]["pos"][0]=-.2;deep["objects"][1]["pos"][0]=.2
# Realized contact leaves bodies overlapping beyond the declared event window.
a=entity("a",size=(.8,.8,.8),pos=(-1.3,.4,0),grounded=True,keyframes=[{"t_sec":1.4,"pos":[-.6,.4,0]},{"t_sec":3,"pos":[-.25,.4,0]}])
b=entity("b",size=(.8,.8,.8),pos=(.2,.4,0),color="blue",grounded=True)
hit={"id":"hit","type":"contact","subjects":["a","b"],"start_sec":1,"end_sec":2.4,"at_sec":1.4,"effects":[{"target":"b","color_id":"cyan"}]}
contact=scene([a,b],[hit])
# Liquid can be within a container; no support-at-rim misfire.
liquid=scene([entity("vessel","prop_or_portal",(1.4,.25,1.4),(0,.125,0),"gray"),
 entity("fluid",size=(.9,.35,.9),pos=(0,.25,0),color="cyan",typ="cylinder",inside="vessel",support="vessel",non_solid="liquid",collision="none")],[hold(["fluid"])])
short=scene([entity("main",grounded=True)],[{"id":"brief","type":"state","subjects":["main"],"start_sec":1,"end_sec":1.167,"effects":[{"target":"main","color_id":"cyan"}]}])
sat_a=scene([entity("main",size=(.95,.95,.95),grounded=True)],[hold(["main"],0,1.5)])
sat_b=scene([entity("main",size=(1.6,1.6,1.6),grounded=True)],[hold(["main"],0,4)])
flight=scene([entity("main",size=(.7,.7,.7),grounded=True,airborne=[[1,2.5]],keyframes=[{"t_sec":1,"pos":[0,.35,0]},{"t_sec":1.7,"pos":[0,1.2,0]},{"t_sec":2.5,"pos":[0,.35,0]}])],[{"id":"up","type":"flight","subjects":["main"],"start_sec":1,"end_sec":2.5}])
occ=scene([entity("main",size=(.8,.8,.8),pos=(0,1,0),support="free"),
 entity("screen","prop_or_portal",(1.8,1.8,.15),(0,1,1),"blue",visible=False,windows=[[1,2.5]],keyframes=[{"t_sec":1,"visible":True},{"t_sec":2.5,"visible":False}])],
 [{"id":"hide","type":"occlusion","subjects":["main","screen"],"start_sec":1,"end_sec":2.5}],False,cam={"mode":"orthographic","span":5,"pos":[0,1,6],"target":[0,1,0]})
unocc=copy.deepcopy(occ);unocc["events"]=[hold(["main"])]
badgroup=copy.deepcopy(union);badgroup["objects"][0].pop("group_id")
badcycle=copy.deepcopy(rest);badcycle["objects"][0]["rest_on"]="actor"
jobs={"union":(union,1),"individual":(single,1),"overlap_union":(overlap_union,1),"prop":(props,1),"rest":(rest,1),"shallow":(shallow,1),"deep":(deep,1),
 "contact":(contact,1),"liquid":(liquid,1),"short":(short,1),"short_no_ruler2":(short,0),"sat_a":(sat_a,1),"sat_b":(sat_b,1),
 "flight":(flight,1),"declared_occlusion":(occ,1),"undeclared_occlusion":(unocc,1),"invalid_group":(badgroup,1),"cycle":(badcycle,1)}
def run(name,t):
 ir,ruler2=t;folder=X/"artifacts/smoke"/name;folder.mkdir(parents=True,exist_ok=True);write(folder/"ir.json",ir)
 args=["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts/bam_runner.py"),"--ir",str(folder/"ir.json"),"--out",str(folder),"--ruler2",str(ruler2),"--preview"]
 with (folder/"log").open("w") as f:subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
 r=read(folder/"validation.json")
 return name,r
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:results=dict(f.result() for f in [pool.submit(run,n,t) for n,t in jobs.items()])
def yes(n):
 z=results[n];return z.get("status")=="PASS" and z.get("gate_pass") is True
def world(n):return results[n].get("world",{}).get("pass")
def proj(n):return results[n].get("projection",{})
def errcode(n,prefix):return any(x["code"].startswith(prefix) for x in results[n].get("world",{}).get("errors",[])+proj(n).get("errors",[]))
def snap(n,id):return results[n]["world"]["snap_stats"][id]
u=proj("union").get("spatial",[{}])[0];o=proj("overlap_union").get("spatial",[{}])[0]
checks={
 "group_union_pass":yes("union") and u.get("member_count")==6 and u.get("min_diam_px",0)>=32,
 "individual_small_fail":not yes("individual") and world("individual") and errcode("individual","diameter:"),
 "overlapping_pixels_not_double_counted":not yes("overlap_union") and o.get("member_count")==5 and o.get("min_diam_px",100)<32,
 "out_of_view_prop_exempt":yes("prop"),
 "moving_surface_auto_snap":yes("rest") and snap("rest","actor")["count"]==124 and snap("rest","actor")["max_abs_correction"]>1,
 "ground_snap_corrects_pose":yes("union") and snap("union","part0")["count"]==124 and snap("union","part0")["max_abs_correction"]>1,
 "shallow_noncontact_allowed":world("shallow") is True,
 "deep_noncontact_rejected":world("deep") is False and errcode("deep","penetration:"),
 "realized_contact_pair_exempt_after_window":world("contact") is True and "a:b" in results["contact"]["world"]["declared_realized_contact_pairs"],
 "liquid_rim_support_exempt":world("liquid") is True and "fluid" in results["liquid"]["world"]["collision_exempt_subjects"],
 "brief_event_rejected_only_with_ruler2":not yes("short") and world("short") and errcode("short","event_bandwidth:") and yes("short_no_ruler2"),
 "margin_beyond_64px_16f_saturates":yes("sat_a") and yes("sat_b") and proj("sat_a").get("safe_margin_score")==proj("sat_b").get("safe_margin_score")==1,
 "flight_suspends_snap":yes("flight") and snap("flight","main")["skipped"]>=35,
 "declared_occlusion_realized":yes("declared_occlusion"),
 "unannounced_occlusion_fails":not yes("undeclared_occlusion") and world("undeclared_occlusion") and errcode("undeclared_occlusion","occlusion:"),
 "missing_group_id_invalid":results["invalid_group"]["status"]=="INVALID_IR",
 "support_cycle_invalid":results["cycle"]["status"]=="INVALID_IR"}
for n,r in results.items():print(n,r.get("status"),r.get("gate_pass"),"world",r.get("world",{}).get("pass"),"projection",r.get("projection",{}).get("pass"),"diag",r.get("diagnostics"),flush=True)
if checks["group_union_pass"]:
 folder=X/"artifacts/smoke/union"
 ret=subprocess.run(["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts/bam_runner.py"),"--ir",str(folder/"ir.json"),"--out",str(folder),"--mode","render"],capture_output=True,text=True)
 checks["proxy_video"]=ret.returncode==0 and read(folder/"render.json")["status"]=="PASS"
r={"status":"PASS" if all(checks.values()) else "FAIL","checks":checks,"at":now(),"scenes":{n:{"status":r["status"],"gate_pass":r.get("gate_pass"),"world_seconds":r.get("world",{}).get("wall_seconds"),"projection_seconds":r.get("projection",{}).get("wall_seconds"),"diagnostic_tokens":r.get("diagnostic_tokens")} for n,r in results.items()}}
write(X/"reports/bam_smoke.json",r)
print("CHECKS",checks)
raise SystemExit(r["status"]!="PASS")
