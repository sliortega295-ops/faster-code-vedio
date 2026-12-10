"""Native single-card Wan renderer worker. Model loaded once per assigned batch.
The GPU preflight is deliberately before any torch/model import."""
from common import *
from gpu_helpers import snapshot,idle
from guard import admit
import argparse, sys, threading
W,H,N,FPS=832,480,81,16
NEGATIVE="Blurring, low quality, mutation, deformation, distortion, static image, text, subtitles, line art, compression artifacts."
FAMILY={"fun_depth":"fun","vace_depth":"vace","vace_style":"vace","sdedit":"sdedit"}
SRC="278a4c3cd29efd988f971fcecf62c4f31860beb6"
def set_imports(family):
    sys.path.insert(0,str(X/"artifacts/env_overlay"))
    if family=="fun":
        sys.path.insert(0,str(X/"artifacts/fun_overlay"))
        sys.path.insert(0,str(X/"artifacts/vendor/FunOfficial"))
def load(family,mp):
    import torch
    if family=="fun":
        from diffusers import FlowMatchEulerDiscreteScheduler
        from omegaconf import OmegaConf
        from videox_fun.models import AutoencoderKLWan,AutoTokenizer,CLIPModel,WanT5EncoderModel,WanTransformer3DModel
        from videox_fun.pipeline import WanFunControlPipeline
        from videox_fun.utils.utils import filter_kwargs
        cfg=OmegaConf.load(X/"artifacts/vendor/FunOfficial/config/wan2.1/wan_civitai.yaml")
        td=torch.bfloat16
        def kw(n):return OmegaConf.to_container(cfg[n])
        k=kw("transformer_additional_kwargs")
        transformer=WanTransformer3DModel.from_pretrained(str(mp/k.get("transformer_subpath","./")),transformer_additional_kwargs=k,low_cpu_mem_usage=True,torch_dtype=td)
        vae=AutoencoderKLWan.from_pretrained(str(mp/cfg["vae_kwargs"]["vae_subpath"]),additional_kwargs=kw("vae_kwargs")).to(td)
        tokenizer=AutoTokenizer.from_pretrained(str(mp/cfg["text_encoder_kwargs"]["tokenizer_subpath"]),local_files_only=True)
        text_encoder=WanT5EncoderModel.from_pretrained(str(mp/cfg["text_encoder_kwargs"]["text_encoder_subpath"]),additional_kwargs=kw("text_encoder_kwargs"),low_cpu_mem_usage=True,torch_dtype=td).eval()
        clip=CLIPModel.from_pretrained(str(mp/cfg["image_encoder_kwargs"]["image_encoder_subpath"])).to(td).eval()
        scheduler=FlowMatchEulerDiscreteScheduler(**filter_kwargs(FlowMatchEulerDiscreteScheduler,kw("scheduler_kwargs")))
        pipe=WanFunControlPipeline(transformer=transformer,vae=vae,tokenizer=tokenizer,text_encoder=text_encoder,scheduler=scheduler,clip_image_encoder=clip)
    else:
        from diffusers import AutoencoderKLWan,WanVACEPipeline,WanVideoToVideoPipeline
        cls=WanVACEPipeline if family=="vace" else WanVideoToVideoPipeline
        vae=AutoencoderKLWan.from_pretrained(str(mp),subfolder="vae",torch_dtype=torch.float32,local_files_only=True)
        pipe=cls.from_pretrained(str(mp),vae=vae,torch_dtype=torch.bfloat16,local_files_only=True)
    pipe.to("cuda:0")
    # full resident inference, not TeaCache, quantization, or CPU/GPU bouncing
    assert all(not p.is_meta for p in pipe.transformer.parameters())
    return pipe

def frames(v,resample=False):
    import numpy as np
    from PIL import Image
    assert sha(v["path"])==v["sha256"]
    if not resample: assert (v["width"],v["height"],v["frames"],v["fps"])==(W,H,N,float(FPS))
    if resample:
        ids=np.rint(np.linspace(0,v["frames"]-1,N)).astype(int);assert len(set(ids))==N
        filt="select="+"+".join(f"eq(n\\,{i})" for i in ids)+f",scale={W}:{H}:flags=lanczos"
    else:filt="null"
    a=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-v","error","-threads","2","-i",v["path"],"-an","-vf",filt,"-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
    assert len(a)==N*H*W*3,(len(a),N*H*W*3)
    return np.frombuffer(a,np.uint8).reshape(N,H,W,3).copy()

def save(a,out):
    import numpy as np
    a=np.asarray(a)
    assert a.shape==(N,H,W,3),a.shape
    assert np.isfinite(a).all()
    if a.dtype!=np.uint8:
        assert a.min()>=-.002 and a.max()<=1.002,(float(a.min()),float(a.max()))
        a=np.rint(np.clip(a,0,1)*255).astype(np.uint8)
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    temp=out.with_suffix(".partial.mp4")
    subprocess.run([str(D/"tools/bin/ffmpeg"),"-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","pipe:0","-an","-c:v","libx264","-preset","fast","-crf","16","-pix_fmt","yuv420p","-threads","2",str(temp)],input=a.tobytes(),check=True)
    temp.replace(out);v=probe(out)
    assert (v["width"],v["height"],v["frames"],v["fps"],v["codec"],v["pixel_format"])==(W,H,N,float(FPS),"h264","yuv420p")
    return v

def technical(video,j):
    import numpy as np
    from PIL import Image,ImageDraw
    a=frames(video);gray=a.astype(np.float32).mean(axis=-1);edge=float((np.abs(np.diff(gray,axis=1)).mean()+np.abs(np.diff(gray,axis=2)).mean())/2)
    r={"gray_std":float(gray.std()),"spatial_gray_std_mean":float(gray.std(axis=(1,2)).mean()),"mean_absolute_spatial_gradient":edge,"first_last_mean_abs_change":float(np.abs(gray[-1]-gray[0]).mean()),"frames_decoded":len(a),"nonblank":bool(gray.std()>3 and gray.std(axis=(1,2)).mean()>3),"technical_only_not_semantic_quality":True}
    if j["smoke"]:
        d=X/"artifacts/figures"/"smoke";d.mkdir(parents=True,exist_ok=True)
        im=Image.new("RGB",(999,218),"white");dr=ImageDraw.Draw(im);dr.text((5,4),j["method"]+" | frame 0 / 40 / 80",fill="#12212f")
        for k,i in enumerate((0,40,80)):
            f=Image.fromarray(a[i]);f.thumbnail((328,190));im.paste(f,(k*333+2,23))
        p=d/(j["method"]+".png");im.save(p);r["preview"]=str(p)
    assert r["nonblank"],"blank/near-constant generated video"
    return r

def generate(pipe,family,j):
    import torch,numpy as np
    from PIL import Image
    arm=j["method"];seed=j["seed"]
    assert sha(j["prompt_path"])==j["prompt_sha256"]
    prompt=Path(j["prompt_path"]).read_text().strip()
    count=0
    def cb(p,i,t,kwargs):
        nonlocal count
        count+=1
        return kwargs
    t0=time.perf_counter()
    generator=torch.Generator(device="cuda:0").manual_seed(seed)
    common=dict(prompt=prompt,negative_prompt=NEGATIVE,width=W,height=H,num_inference_steps=50,generator=generator,callback_on_step_end=cb)
    inputs={}
    if family=="fun":
        from videox_fun.utils.utils import get_video_to_video_latent
        v=j["depth"];assert sha(v["path"])==v["sha256"]
        control,mask,ref,clip=get_video_to_video_latent(v["path"],video_length=N,sample_size=[H,W],fps=FPS,ref_image=None)
        assert control.shape==(1,3,N,H,W) and control.min()>=0 and control.max()<=1
        inputs={"depth":v,"shape":list(control.shape),"range":[float(control.min()),float(control.max())],"reference_image":None,"source":"official video-to-video latent input helper"}
        torch.cuda.synchronize();infer_start=time.perf_counter()
        with torch.no_grad():
            res=pipe(**common,num_frames=N,guidance_scale=6.0,control_video=control,ref_image=ref,clip_image=clip).videos
        torch.cuda.synchronize();infer_s=time.perf_counter()-infer_start
        a=res.detach().cpu().numpy() if isinstance(res,torch.Tensor) else np.asarray(res)
        assert a.shape==(1,3,N,H,W),a.shape
        a=a[0].transpose(1,2,3,0)
    elif family=="vace":
        v=j["depth"];a0=frames(v);video=[Image.fromarray(x) for x in a0]
        # Official VACE prepare_source(src_video, None, ...): ones mask.
        # Depth belongs to the reactive conditioning channel, not the retained
        # RGB/inactive channel. Do not pass a black inpainting preservation mask.
        mask=None
        ref=None
        if arm=="vace_style":
            path=j["style"]["path"];assert sha(path)==j["style"]["sha256"]
            ref=[Image.open(path).convert("RGB")]
            common["prompt"]+="\n\nUse the reference image only for visual style, colors, lighting and texture. Do not copy its spatial composition or patch mosaic. Follow the control video for structure, motion and timing."
        inputs={"depth":v,"mask":"None (official all-ones reactive generation mask; depth is conditioning, not retained RGB)","adapter_amendment":"P7-VACE-01","reference_image":j["style"],"conditioning_scale":1.0}
        torch.cuda.synchronize();infer_start=time.perf_counter()
        with torch.no_grad():res=pipe(**common,video=video,mask=mask,reference_images=ref,num_frames=N,guidance_scale=5.0,conditioning_scale=1.0,output_type="np").frames
        torch.cuda.synchronize();infer_s=time.perf_counter()-infer_start
        a=np.asarray(res[0])
    else:
        v=j["proxy"];video=[Image.fromarray(x) for x in frames(v,resample=True)]
        rp=j["render_prompt"];assert sha(rp["path"])==rp["sha256"]
        common["prompt"]=Path(rp["path"]).read_text().strip()
        inputs={"rgb_proxy":v,"resampled_frames":N,"strength":.7,"reference_image":None,"method":"native WanVideoToVideoPipeline SDEdit add-noise then denoise; no trained control adapter"}
        torch.cuda.synchronize();infer_start=time.perf_counter()
        with torch.no_grad():res=pipe(**common,video=video,strength=.7,guidance_scale=6.0,output_type="np").frames
        torch.cuda.synchronize();infer_s=time.perf_counter()-infer_start
        a=np.asarray(res[0])
    v=save(a,j["output"]);check=technical(v,j)
    return {"video":v,"inputs":inputs,"prompt_used":common["prompt"],"negative_prompt":NEGATIVE,"inference_seconds":infer_s,"service_seconds":time.perf_counter()-t0,"requested_steps":50,"actual_steps":count,"guidance":6 if family!="vace" else 5,"technical":check}

def main():
    p=argparse.ArgumentParser();p.add_argument("--queue",required=True,type=Path);p.add_argument("--card",required=True,type=int);p.add_argument("--batch-id",required=True);a=p.parse_args()
    assert a.card!=6 and os.environ.get("CUDA_VISIBLE_DEVICES")==str(a.card)
    jlist=read(a.queue);assert jlist
    family=FAMILY[jlist[0]["method"]];assert all(FAMILY[j["method"]]==family for j in jlist)
    before=admit(a.card,"initial")
    set_imports(family)
    import torch
    second=admit(a.card,"before_cuda_init",already_admitted=True)
    torch.cuda.init();assert torch.cuda.device_count()==1
    import diffusers,transformers
    report=X/"reports/workers"/(a.batch_id+".json")
    rec={"status":"STARTING","batch_id":a.batch_id,"family":family,"card":a.card,"preflight":before,"before_cuda":second,"started_at":now(),"jobs":[j["id"] for j in jlist],"versions":{"torch":torch.__version__,"diffusers":diffusers.__version__,"transformers":transformers.__version__}}
    write(report,rec)
    asset=read(X/"reports"/("assets_"+family+".json"));assert asset["status"]=="PASS"
    t=time.perf_counter();pipe=None
    try:
        print(now(),"LOAD",family,a.card,flush=True)
        pipe=load(family,Path(asset["model_path"]));torch.cuda.synchronize()
        load_s=time.perf_counter()-t
        model_params={k:sum(p.numel() for p in getattr(pipe,k).parameters()) for k in ("transformer","text_encoder","vae")}
        if family=="fun":model_params["clip_image_encoder"]=sum(p.numel() for p in pipe.clip_image_encoder.parameters())
        expected=asset["parameters"]["tensor_elements"]
        state_elements=sum(v.numel() for v in pipe.transformer.state_dict().values())
        assert state_elements==expected,("transformer stored tensor parity",state_elements,expected)
        rec.update(status="READY",model_load_seconds=load_s,model_parameters=model_params,transformer_state_elements=state_elements,scheduler=dict(pipe.scheduler.config));write(report,rec)
        print(now(),"READY",family,load_s,model_params,flush=True)
        for j in jlist:
            out=Path(j["receipt"]);old=read(out) if out.exists() else None
            if old and old["status"]=="PASS":continue
            attempt=len(list((X/"reports/attempts"/j["id"]).glob("*.json")))+1
            prev=Path(j["output"])
            if prev.exists():prev.rename(prev.with_name(prev.stem+f".attempt{attempt-1}.mp4"))
            torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
            peak=[0];done=threading.Event()
            def monitor():
                while not done.is_set():
                    try:peak[0]=max(peak[0],next(g["used_mib"] for g in snapshot()["gpus"] if g["index"]==a.card))
                    except Exception:pass
                    done.wait(1.0)
            th=threading.Thread(target=monitor,daemon=True);th.start()
            start=time.perf_counter();r={"job":j["id"],"pilot":j["pilot"],"method":j["method"],"status":"FAIL","attempt":attempt,"started_at":now(),"worker":{"model_load_seconds":load_s,"batch_id":a.batch_id,"visible_physical_gpus":str(a.card),"model_parameters":model_params,"family":family,"scheduler":dict(pipe.scheduler.config)}}
            try:
                print(now(),"START",j["id"],flush=True);r["worker"].update(generate(pipe,family,j));r["status"]="PASS"
            except BaseException as e:
                r["error"]=err(e);print(r["error"]["traceback"],flush=True)
            finally:
                done.set();th.join(4)
                r["worker"].update(torch_peak_memory={"allocated_mib":torch.cuda.max_memory_allocated()/2**20,"reserved_mib":torch.cuda.max_memory_reserved()/2**20},max_vram_mib=peak[0],generation_attempt_seconds=time.perf_counter()-start)
                r["finished_at"]=now();write(X/"reports/attempts"/j["id"]/(f"attempt{attempt:02d}.json"),r);write(out,r)
                print(now(),r["status"],j["id"],r["worker"].get("inference_seconds"),peak[0],flush=True)
            if j["smoke"] and r["status"]!="PASS":break
            if r["status"]!="PASS":torch.cuda.empty_cache()
        rec.update(status="DONE",finished_at=now())
    except BaseException as e:
        rec.update(status="FAIL",error=err(e),finished_at=now());print(rec["error"]["traceback"],flush=True)
    finally:
        rec["torch_peak_after_load_mib"]=torch.cuda.max_memory_reserved()/2**20
        write(report,rec)
        del pipe
        torch.cuda.empty_cache()
    return int(rec["status"]!="DONE")
if __name__=="__main__":raise SystemExit(main())
