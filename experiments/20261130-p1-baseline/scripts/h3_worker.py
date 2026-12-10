from common import *
import argparse
p=argparse.ArgumentParser()
p.add_argument("--case",choices=CASES,required=True);p.add_argument("--keep-steps",type=int,choices=[0,5],required=True)
p.add_argument("--seed",type=int,default=42);p.add_argument("--text-device",required=True);p.add_argument("--generation-device",required=True)
p.add_argument("--output",type=Path,required=True);p.add_argument("--receipt",type=Path,required=True)
a=p.parse_args()
import torch
from cvm import check_video
from cvm.video import H3,generate
record={"case":a.case,"keep_steps":a.keep_steps,"seed":a.seed,"model":str(D/"models/MiniMax-H3-ref2va"),
        "visible_physical_gpus":os.environ.get("CUDA_VISIBLE_DEVICES"),"gpu_count":torch.cuda.device_count(),
        "text_device":a.text_device,"generation_device":a.generation_device,"started_at":now(),"phase_calls":[]}
raw=read(X/"configs/case_inputs.json")[a.case]
path=Path(raw["h3_proxy"]["path"]);ref=Path(raw["reference"]["path"]);prompt=Path(raw["prompt"]["path"]).read_text().strip()
record["inputs"]={"proxy":raw["h3_proxy"],"original_proxy":raw["official_proxy"],"reference":raw["reference"],"prompt":raw["prompt"],"adaptation":raw["h3_adaptation"]}
torch.cuda.init()
for i in range(torch.cuda.device_count()):
    tmp=torch.empty(1,device=f"cuda:{i}"); del tmp
    torch.cuda.reset_peak_memory_stats(i)
for name in ("load","proxy","image","condition","predict","decode","close"):
    orig=getattr(H3,name)
    def wrapped(self,*args,_orig=orig,_name=name,**kwargs):
        t=time.perf_counter()
        i=len([x for x in record["phase_calls"] if x["phase"]==_name])+1
        print(now(),_name,i,"start",flush=True)
        try: return _orig(self,*args,**kwargs)
        finally:
            s=time.perf_counter()-t
            record["phase_calls"].append({"phase":_name,"call":i,"seconds_host_wall":s})
            if _name=="load": record["model_load_seconds"]=s
            print(now(),_name,i,"end",round(s,3),flush=True)
    setattr(H3,name,wrapped)
t=time.perf_counter()
try:
    generate(path,ref,prompt,D/"models/MiniMax-H3-ref2va",a.output,seed=a.seed,keep_steps=a.keep_steps,text_device=a.text_device,generation_device=a.generation_device)
    record["generate_wall_seconds"]=time.perf_counter()-t
    record["post_load_wall_seconds"]=record["generate_wall_seconds"]-record["model_load_seconds"]
    check_video(a.output,audio=True)
    record["video"]=probe(a.output)
    record["check_video"]="PASS";record["status"]="PASS"
except Exception as e:
    record["generate_wall_seconds"]=time.perf_counter()-t
    record["status"]="FAIL";record["error"]=record_error(e)
    print(record["error"]["traceback"],flush=True)
finally:
    record["torch_peak_memory"]=[{"logical_device":i,"allocated_mib":torch.cuda.max_memory_allocated(i)/2**20,
                                   "reserved_mib":torch.cuda.max_memory_reserved(i)/2**20} for i in range(torch.cuda.device_count())]
    record["finished_at"]=now()
    write(a.receipt,record)
if record["status"]!="PASS": raise SystemExit(1)

