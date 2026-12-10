from p15_common import *
import argparse,collections
p=argparse.ArgumentParser()
p.add_argument("--case",choices=CASES,required=True);p.add_argument("--keep-steps",type=int,choices=(0,2),required=True)
p.add_argument("--seed",type=int,default=42);p.add_argument("--output",type=Path,required=True);p.add_argument("--receipt",type=Path,required=True)
a=p.parse_args();assert a.seed==SEED
import torch,gc
from safetensors.torch import load_file
from peft import LoraConfig
from cvm import check_video
import cvm.video as cv
proto=read(C15/"protocol.json");assert proto["status"]=="PASS" and proto["checkpoint_sha256"]==EXPECTED_SHA
record={"case":a.case,"seed":a.seed,"keep_steps":a.keep_steps,"steps":STEPS,"model":str(BASE),"lora_path":str(LORA),
        "lora_sha256":EXPECTED_SHA,"lora_alpha":ALPHA,"lora_rank":RANK,"lora_scale":1.0,"effective_scale":ALPHA/RANK,
        "visible_physical_gpus":os.environ.get("CUDA_VISIBLE_DEVICES"),"gpu_count":torch.cuda.device_count(),
        "text_device":"cuda:0","generation_device":"cuda:0","started_at":now(),"phase_calls":[],"step_trace":[]}
assert record["gpu_count"]==1
case=read(X/"configs/case_inputs.json")[a.case]
proxy=Path(case["h3_proxy"]["path"]);ref=Path(case["reference"]["path"]);prompt=Path(case["prompt"]["path"]).read_text().strip()
record["inputs"]={"proxy":case["h3_proxy"],"original_proxy":case["official_proxy"],"reference":case["reference"],"prompt":case["prompt"],"adaptation":case["h3_adaptation"]}
torch.cuda.init();tmp=torch.empty(1,device="cuda:0");del tmp;torch.cuda.reset_peak_memory_stats(0)
def attach_lora(model):
    state=load_file(str(LORA),device="cpu")
    names=sorted(proto["targets"])
    assert len(state)==624
    # Exact checkpoint module names, not a loose suffix heuristic.
    for name in names:
        module=model.get_submodule(name)
        assert tuple(module.weight.shape)==tuple(proto["targets"][name]["base_shape"]),(name,module.weight.shape)
    model.add_adapter(LoraConfig(r=RANK,lora_alpha=ALPHA,init_lora_weights=False,target_modules=names,use_rslora=False))
    params={n:v for n,v in model.named_parameters() if ".lora_A." in n or ".lora_B." in n}
    assert set(params)==set(state),(list(set(params)-set(state))[:5],list(set(state)-set(params))[:5])
    assert all(params[n].shape==state[n].shape for n in state)
    incompatible=model.load_state_dict(state,strict=False)
    assert not incompatible.unexpected_keys
    assert not any(".lora_A." in k or ".lora_B." in k for k in incompatible.missing_keys)
    model.set_adapters("default",weights=1.0)
    for name in names:
        layer=model.get_submodule(name)
        assert abs(float(layer.scaling["default"])-ALPHA/RANK)<1e-12
    # Verify that each named parameter was really loaded, not just matched.
    assert all(torch.equal(params[k].detach().cpu(),v.to(dtype=params[k].dtype)) for k,v in state.items())
    model.requires_grad_(False);model.eval()
    info={"loaded_tensors":len(state),"loaded_modules":len(names),"all_tensor_values_equal_after_dtype_cast":True,
          "rank":RANK,"alpha":ALPHA,"runtime_scale":1.0,"effective_scale":ALPHA/RANK,
          "parameter_dtypes":dict(collections.Counter(str(v.dtype) for v in params.values())),
          "parameter_devices":dict(collections.Counter(str(v.device) for v in params.values())),
          "fused":False,"active_partition":"transformer_ref"}
    del state,params
    gc.collect()
    return info
orig_load=cv.H3.load
def load(self,*args,**kw):
    t=time.perf_counter();print(now(),"base component load start",flush=True)
    orig_load(self,*args,**kw)
    record["base_component_load_seconds"]=time.perf_counter()-t
    print(now(),"base load end",record["base_component_load_seconds"],"LoRA attach start",flush=True)
    tt=time.perf_counter();record["lora_validation"]=attach_lora(self.transformer)
    record["lora_attach_seconds"]=time.perf_counter()-tt
    record["model_load_seconds"]=time.perf_counter()-t
    print(now(),"LoRA attach PASS",record["lora_validation"],"load",record["model_load_seconds"],flush=True)
cv.H3.load=load
conditions={}
for name in ("proxy","image","condition","predict","decode","close"):
    orig=getattr(cv.H3,name)
    def wrapped(self,*args,_orig=orig,_name=name,**kwargs):
        t=time.perf_counter();i=len([q for q in record["phase_calls"] if q["phase"]==_name])+1
        print(now(),_name,i,"start",flush=True)
        try:
            if _name=="predict":
                cond=args[0];label=conditions[id(cond)]
                assert label==("full" if i<=a.keep_steps else "base"),(i,label)
                g=self.generation
                if i==1:
                    record["scheduler"]={"video_shift":g.scheduler.shift,"audio_shift":g.audio_scheduler.shift,
                        "video_sigmas":g.scheduler.sigmas.detach().cpu().tolist(),"audio_sigmas":g.audio_scheduler.sigmas.detach().cpu().tolist(),
                        "video_timesteps":g.scheduler.timesteps.detach().cpu().tolist(),"audio_timesteps":g.audio_scheduler.timesteps.detach().cpu().tolist()}
                    assert len(record["scheduler"]["video_timesteps"])==len(record["scheduler"]["audio_timesteps"])==STEPS
                    assert (g.scheduler.shift,g.audio_scheduler.shift)==(12,3)
                record["step_trace"].append({"step":i,"condition":label,"reference_rows":int(cond.rows.shape[0]),
                    "packed_video_rows":int(cond.layout["video_indices"].numel()),"text_rows":int(cond.layout["text_indices"].numel()),
                    "video_t":float(args[3]),"audio_t":float(args[4])})
            v=_orig(self,*args,**kwargs)
            if _name=="condition":
                conditions[id(v)]="base" if i==1 else "full"
            return v
        finally:
            elapsed=time.perf_counter()-t
            record["phase_calls"].append({"phase":_name,"call":i,"seconds_host_wall":elapsed})
            if _name=="predict" and len(record["step_trace"])>=i:record["step_trace"][i-1]["seconds_host_wall"]=elapsed
            print(now(),_name,i,"end",round(elapsed,3),flush=True)
    setattr(cv.H3,name,wrapped)
# Only this process's imported module attribute is overridden. The upstream function/file remains unchanged.
assert cv.STEPS==20
cv.STEPS=STEPS
t=time.perf_counter()
try:
    cv.generate(proxy,ref,prompt,BASE,a.output,seed=a.seed,keep_steps=a.keep_steps,text_device="cuda:0",generation_device="cuda:0")
    record["generate_wall_seconds"]=time.perf_counter()-t
    cleanup=sum(q["seconds_host_wall"] for q in record["phase_calls"] if q["phase"]=="close")
    record["cleanup_seconds"]=cleanup;record["to_video_output_seconds"]=record["generate_wall_seconds"]-cleanup
    record["post_load_wall_seconds"]=record["generate_wall_seconds"]-record["model_load_seconds"]
    assert len(record["step_trace"])==8 and sum(q["condition"]=="full" for q in record["step_trace"])==a.keep_steps
    check_video(a.output,audio=True);record["video"]=probe(a.output)
    record["status"]="PASS";record["check_video"]="PASS"
except Exception as e:
    record["generate_wall_seconds"]=time.perf_counter()-t;record["status"]="FAIL";record["error"]=record_error(e)
    print(record["error"]["traceback"],flush=True)
finally:
    record["torch_peak_memory"]={"allocated_mib":torch.cuda.max_memory_allocated(0)/2**20,"reserved_mib":torch.cuda.max_memory_reserved(0)/2**20}
    record["finished_at"]=now();write(a.receipt,record)
raise SystemExit(record["status"]!="PASS")

