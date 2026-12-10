from common import *
import argparse,csv,yaml
from gpu_helpers import snapshot,idle
from guard import admit
p=argparse.ArgumentParser();p.add_argument("--job",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--receipt",type=Path,required=True)
a=p.parse_args();j=read(a.job);assert j["type"]=="edenlive" and j["steps"]==4 and j["seed"]==42
card=int(os.environ["CUDA_VISIBLE_DEVICES"]);admit(card,"initial")
import torch
import edenlive.inference.offline as offline
from edenlive.inference.engine import InferenceEngine
c=read(j["coding_receipt"]);assert c["status"]=="PASS";proxy=Path(c["proxy"]["path"]);ref=Path(c["cover"]["path"]);prompt_path=Path(c["render_prompt"]["path"]);assert sha(proxy)==c["proxy"]["sha256"] and sha(ref)==c["cover"]["sha256"] and sha(prompt_path)==c["render_prompt"]["sha256"];prompt=prompt_path.read_text().strip()
record={**j,"visible_physical_gpus":os.environ.get("CUDA_VISIBLE_DEVICES"),"gpu_count":torch.cuda.device_count(),"started_at":now(),
        "input_hashes":{"proxy":sha(proxy),"reference":sha(ref),"prompt":sha(prompt_path)}}
assert record["gpu_count"]==1
stem=a.receipt.stem.replace(".worker","")
root=X/"artifacts/videos"/j["id"]/("eden_"+stem)
staging=root/"input";staging.mkdir(parents=True,exist_ok=True)
for name,target in (("recording.mp4",proxy),("cover.png",ref)):
    path=staging/name
    if not path.exists():path.symlink_to(target.resolve())
    assert path.resolve()==target.resolve()
write(staging/"prompts.json",{"staticPrompt":prompt,"dynamicPrompts":[],"durationMs":round(probe(proxy)["duration_seconds"]*1000)})
manifest=root/"manifest.csv"
with manifest.open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=["id","prompt","proxy_video","first_frame"]);w.writeheader();w.writerow({"id":"candidate","prompt":prompt,"proxy_video":str(staging/"recording.mp4"),"first_frame":str(staging/"cover.png")})
src=D/"repos/EdenLive/edenlive/configs/wan22_5b_720p_few_step.yaml";cfg=yaml.safe_load(src.read_text())
cfg["model"]["pretrained_dir"]=str(D/"models/EdenLive")
cfg["data"]["dataset"]["params"].update(path=str(manifest),root=str(staging.parent),max_frames=None)
outroot=root/"out";cfg["inference"].update(output_dir=str(outroot),max_batches=1,seed=42)
assert cfg["inference"]["num_inference_steps"]==4 and cfg["inference"]["use_image_condition"]
config=root/"resolved.yaml";config.write_text(yaml.safe_dump(cfg,sort_keys=False,allow_unicode=True))
record.update(config=str(config),upstream_config_sha256=sha(src),adaptation={"native":"RecordingManifestDataset official center crop/resize, 24fps, 1+4k frames, every 4th RGB proxy frame","cover":"deterministic decoded first frame of the same BAM proxy (no external reference)","prompt":"original prompt plus same deterministic semantic-color mapping"})
admit(card,"post_import",already_admitted=True)
torch.cuda.init();tmp=torch.empty(1,device="cuda:0");del tmp;torch.cuda.reset_peak_memory_stats(0)
build=offline.build_model_adapter
def timed_build(*args,**kwargs):
    model=build(*args,**kwargs);load=model.load_components
    def timed(*a,**kw):
        t=time.perf_counter();print(now(),"model load start",flush=True)
        try:return load(*a,**kw)
        finally:
            torch.cuda.synchronize();dt=time.perf_counter()-t;record.setdefault("model_load_seconds",dt);record.setdefault("model_load_call_seconds",[]).append(dt)
            print(now(),"model load end",dt,flush=True)
    model.load_components=timed
    return model
offline.build_model_adapter=timed_build
gen=InferenceEngine.generate
def timed_gen(self,*args,**kw):
    torch.cuda.synchronize();t=time.perf_counter();print(now(),"engine.generate start",flush=True)
    try:return gen(self,*args,**kw)
    finally:
        torch.cuda.synchronize();record["engine_generate_seconds"]=time.perf_counter()-t;print(now(),"engine.generate end",record["engine_generate_seconds"],flush=True)
InferenceEngine.generate=timed_gen
start=time.perf_counter()
try:
    offline.run_offline_inference(cfg)
    record["generate_wall_seconds"]=time.perf_counter()-start;record["to_video_output_seconds"]=record["generate_wall_seconds"]
    base=outroot/"save/inference/base";vpath=base/"candidate.mp4"
    record["input_metadata"]=read(base/"candidate_input.json");record["request"]=read(base/"candidate_request.json")
    assert vpath.is_file();a.output.parent.mkdir(parents=True,exist_ok=True)
    if a.output.exists():raise FileExistsError(a.output)
    a.output.symlink_to(vpath)
    record["video"]=probe(a.output);expected=record["input_metadata"]["input"];v=record["video"]
    assert (v["width"],v["height"],v["frames"],v["fps"],v["codec"],v["pixel_format"],v["audio_streams"])==(expected["width"],expected["height"],expected["num_frames"],expected["fps"],"h264","yuv420p",0)
    record["condition_proxy_video"]=probe(base/"candidate_proxy.mp4")
    import numpy as np
    from PIL import Image,ImageDraw
    ids=[0,v["frames"]//2,v["frames"]-1];filt="select="+"+".join(f"eq(n\\,{i})" for i in ids)+",scale=328:190"
    raw=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-v","error","-threads","2","-i",str(a.output),"-an","-vf",filt,"-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
    ar=np.frombuffer(raw,np.uint8).reshape(3,190,328,3);gray=ar.astype(np.float32).mean(axis=-1)
    record["technical"]={"gray_std":float(gray.std()),"spatial_gray_std_mean":float(gray.std(axis=(1,2)).mean()),"nonblank":bool(gray.std()>3 and gray.std(axis=(1,2)).mean()>3),"technical_only_not_semantic_quality":True}
    assert record["technical"]["nonblank"],"blank EdenLive video"
    if j.get("smoke"):
        dest=X/"artifacts/figures/smoke/edenlive.png";dest.parent.mkdir(parents=True,exist_ok=True)
        im=Image.new("RGB",(999,218),"white");ImageDraw.Draw(im).text((5,4),"edenlive | first / middle / last",fill="black")
        for i,fr in enumerate(ar):im.paste(Image.fromarray(fr),(i*333+2,23))
        im.save(dest);record["technical"]["preview"]=str(dest)
    record["status"]="PASS"
except Exception as e:
    record["generate_wall_seconds"]=time.perf_counter()-start;record["status"]="FAIL";record["error"]=err(e);print(record["error"]["traceback"],flush=True)
finally:
    record["torch_peak_memory"]={"allocated_mib":torch.cuda.max_memory_allocated(0)/2**20,"reserved_mib":torch.cuda.max_memory_reserved(0)/2**20}
    record["finished_at"]=now();write(a.receipt,record)
raise SystemExit(record["status"]!="PASS")

