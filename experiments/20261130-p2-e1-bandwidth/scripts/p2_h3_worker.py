from common import *
import argparse
p=argparse.ArgumentParser();p.add_argument("--job",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--receipt",type=Path,required=True)
a=p.parse_args();j=read(a.job);assert j["type"]=="h3" and j["steps"]==20 and j["seed"]==42 and j["keep"] in (0,5)
import torch
from cvm import check_video
import cvm.video as cv
assert cv.STEPS==20
proxy=Path(j["proxy"]);ref=Path(j["generation_reference"]);prompt_path=Path(j["prompt"]);prompt=prompt_path.read_text().strip()
check_video(proxy);assert ref.is_file() and prompt
record={**j,"visible_physical_gpus":os.environ.get("CUDA_VISIBLE_DEVICES"),"gpu_count":torch.cuda.device_count(),
        "text_device":"cuda:0","generation_device":"cuda:0","started_at":now(),"phase_calls":[],"step_trace":[],
        "input_hashes":{"proxy":sha(proxy),"reference":sha(ref),"prompt":sha(prompt_path)}}
assert record["gpu_count"]==1
torch.cuda.init();tmp=torch.empty(1,device="cuda:0");del tmp;torch.cuda.reset_peak_memory_stats(0)
conds={}
for name in ("load","proxy","image","condition","predict","decode","close"):
    orig=getattr(cv.H3,name)
    def wrapped(self,*args,_orig=orig,_name=name,**kwargs):
        t=time.perf_counter();i=len([x for x in record["phase_calls"] if x["phase"]==_name])+1
        print(now(),_name,i,"start",flush=True)
        try:
            if _name=="predict":
                cond=args[0];label=conds[id(cond)]
                assert label==("full" if i<=j["keep"] else "base"),(i,label)
                if i==1:
                    g=self.generation;assert (g.scheduler.shift,g.audio_scheduler.shift)==(12,3)
                    record["scheduler"]={"video_sigmas":g.scheduler.sigmas.cpu().tolist(),"audio_sigmas":g.audio_scheduler.sigmas.cpu().tolist(),
                                         "video_shift":12,"audio_shift":3}
                    assert len(record["scheduler"]["video_sigmas"])==21
                record["step_trace"].append({"step":i,"condition":label,"reference_rows":int(cond.rows.shape[0]),
                    "packed_video_rows":int(cond.layout["video_indices"].numel()),"text_rows":int(cond.layout["text_indices"].numel()),
                    "video_t":float(args[3]),"audio_t":float(args[4])})
            v=_orig(self,*args,**kwargs)
            if _name=="condition":conds[id(v)]="base" if i==1 else "full"
            return v
        finally:
            dt=time.perf_counter()-t;record["phase_calls"].append({"phase":_name,"call":i,"seconds_host_wall":dt})
            if _name=="load":record["model_load_seconds"]=dt
            if _name=="predict" and len(record["step_trace"])>=i:record["step_trace"][i-1]["seconds_host_wall"]=dt
            print(now(),_name,i,"end",round(dt,3),flush=True)
    setattr(cv.H3,name,wrapped)
start=time.perf_counter()
try:
    cv.generate(proxy,ref,prompt,D/"models/MiniMax-H3-ref2va",a.output,seed=42,keep_steps=j["keep"],text_device="cuda:0",generation_device="cuda:0")
    record["generate_wall_seconds"]=time.perf_counter()-start
    cleanup=sum(x["seconds_host_wall"] for x in record["phase_calls"] if x["phase"]=="close")
    record["cleanup_seconds"]=cleanup;record["to_video_output_seconds"]=record["generate_wall_seconds"]-cleanup
    assert len(record["step_trace"])==20 and sum(q["condition"]=="full" for q in record["step_trace"])==j["keep"]
    check_video(a.output,audio=True);record["video"]=probe(a.output);record["status"]="PASS";record["check_video"]="PASS"
except Exception as e:
    record["generate_wall_seconds"]=time.perf_counter()-start;record["status"]="FAIL";record["error"]=record_error(e);print(record["error"]["traceback"],flush=True)
finally:
    record["torch_peak_memory"]={"allocated_mib":torch.cuda.max_memory_allocated(0)/2**20,"reserved_mib":torch.cuda.max_memory_reserved(0)/2**20}
    record["finished_at"]=now();write(a.receipt,record)
raise SystemExit(record["status"]!="PASS")

