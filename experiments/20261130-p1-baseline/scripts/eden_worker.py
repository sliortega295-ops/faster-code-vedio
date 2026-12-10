from common import *
import argparse,csv,yaml
p=argparse.ArgumentParser()
p.add_argument("--case",choices=CASES,required=True);p.add_argument("--output-dir",type=Path,required=True)
p.add_argument("--receipt",type=Path,required=True)
a=p.parse_args()
import torch
import edenlive.inference.offline as offline
from edenlive.inference.engine import InferenceEngine
raw=read(X/"configs/case_inputs.json")[a.case]
inputs=X/"artifacts/edenlive/inputs"/a.case
inputs.mkdir(parents=True,exist_ok=True)
for name,target in {"recording.mp4":raw["official_proxy"]["path"],"cover.png":raw["reference"]["path"]}.items():
    pth=inputs/name
    if not pth.exists(): pth.symlink_to(target)
    assert pth.resolve()==Path(target).resolve()
write(inputs/"prompts.json",{"staticPrompt":raw["prompt"]["text"],"dynamicPrompts":[],
                            "durationMs":round(raw["official_proxy"]["duration_seconds"]*1000)})
manifest=X/"configs"/f"eden_{a.case}.csv"
with manifest.open("w",encoding="utf-8",newline="") as fd:
    writer=csv.DictWriter(fd,fieldnames=["id","prompt","proxy_video","first_frame"]);writer.writeheader()
    writer.writerow({"id":a.case,"prompt":raw["prompt"]["text"],"proxy_video":str(inputs/"recording.mp4"),"first_frame":str(inputs/"cover.png")})
cfg_src=D/"repos/EdenLive/edenlive/configs/wan22_5b_720p_few_step.yaml"
cfg=yaml.safe_load(cfg_src.read_text())
cfg["model"]["pretrained_dir"]=str(D/"models/EdenLive")
cfg["data"]["dataset"]["params"].update(path=str(manifest),root=str(inputs.parent),max_frames=None)
cfg["inference"].update(output_dir=str(a.output_dir),max_batches=1,seed=42)
assert cfg["inference"]["num_inference_steps"]==4 and cfg["inference"]["use_image_condition"]
cfg_path=X/"configs"/f"eden_{a.case}.yaml"
cfg_path.write_text(yaml.safe_dump(cfg,sort_keys=False,allow_unicode=True))
record={"case":a.case,"seed":42,"original_yaml_seed":2026092901,"steps":4,"gpu_count":torch.cuda.device_count(),
        "visible_physical_gpus":os.environ["CUDA_VISIBLE_DEVICES"],"config":str(cfg_path),"upstream_config":str(cfg_src),
        "upstream_config_sha256":sha(cfg_src),"manifest":str(manifest),"inputs":raw,"started_at":now(),
        "adaptation":{"proxy":"original official code_video.mp4 as recording.mp4; official RecordingManifestDataset performs center crop and bilinear resize, 24fps alignment, 1+4k length and one input frame per latent of 4 native frames",
                      "cover":"original reference.png as cover.png; EdenLive treats it as first-frame image condition, unlike H3 style-only reference use",
                      "prompt":"original prompt as staticPrompt; empty dynamicPrompts; same static text for every chunk",
                      "seed":"changed YAML default to 42 to align P1 seeds, not a matched inter-model RNG"}}
assert record["gpu_count"]==1
torch.cuda.init()
tmp=torch.empty(1,device="cuda:0"); del tmp
torch.cuda.reset_peak_memory_stats(0)
orig=offline.build_model_adapter
def build(*args,**kwargs):
    model=orig(*args,**kwargs)
    load=model.load_components
    def timed(*a,**kw):
        t=time.perf_counter();print(now(),"model load start",flush=True)
        try: return load(*a,**kw)
        finally:
            torch.cuda.synchronize()
            elapsed=time.perf_counter()-t
            record.setdefault("model_load_seconds",elapsed)
            record.setdefault("model_load_call_seconds",[]).append(elapsed)
            print(now(),"model load end",elapsed,flush=True)
    model.load_components=timed
    return model
offline.build_model_adapter=build
orig_generate=InferenceEngine.generate
def timed_generate(self,*args,**kwargs):
    torch.cuda.synchronize()
    t=time.perf_counter();print(now(),"engine.generate start",flush=True)
    try: return orig_generate(self,*args,**kwargs)
    finally:
        torch.cuda.synchronize()
        record["engine_generate_seconds"]=time.perf_counter()-t
        print(now(),"engine.generate end",record["engine_generate_seconds"],flush=True)
InferenceEngine.generate=timed_generate
t=time.perf_counter()
try:
    offline.run_offline_inference(cfg)
    record["generate_wall_seconds"]=time.perf_counter()-t
    base=a.output_dir/"save/inference/base"
    path=base/f"{a.case}.mp4"
    record["video"]=probe(path)
    record["input_metadata"]=read(base/f"{a.case}_input.json")
    record["request"]=read(base/f"{a.case}_request.json")
    expected=record["input_metadata"]["input"]
    actual=record["video"]
    assert (actual["width"],actual["height"],actual["fps"],actual["frames"])==(expected["width"],expected["height"],expected["fps"],expected["num_frames"]),(actual,expected)
    record["status"]="PASS"
except Exception as e:
    record["generate_wall_seconds"]=time.perf_counter()-t
    record["status"]="FAIL";record["error"]=record_error(e)
    print(record["error"]["traceback"],flush=True)
finally:
    record["torch_peak_memory"]=[{"logical_device":0,"allocated_mib":torch.cuda.max_memory_allocated(0)/2**20,
                                   "reserved_mib":torch.cuda.max_memory_reserved(0)/2**20}]
    record["finished_at"]=now()
    write(a.receipt,record)
if record["status"]!="PASS": raise SystemExit(1)

