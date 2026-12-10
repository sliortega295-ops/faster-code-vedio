from common import *
from edenlive.data.recording_manifest import prepare_recording,prompt_schedule
import torch
assert not torch.cuda.is_available(),"CPU-only preflight"
for case in CASES:
    raw=read(X/"configs/case_inputs.json")[case]
    base=X/"artifacts/edenlive/inputs"/case
    base.mkdir(parents=True,exist_ok=True)
    for name,target in {"recording.mp4":raw["official_proxy"]["path"],"cover.png":raw["reference"]["path"]}.items():
        p=base/name
        if not p.exists(): p.symlink_to(target)
        assert p.resolve()==Path(target).resolve()
    write(base/"prompts.json",{"staticPrompt":raw["prompt"]["text"],"dynamicPrompts":[],
                             "durationMs":round(raw["official_proxy"]["duration_seconds"]*1000)})
    t=time.perf_counter()
    proxy,cover,info,meta=prepare_recording(base,width=1280,height=704,fps=24,max_frames=None,cover_path=base/"cover.png")
    schedule=prompt_schedule(meta,info["num_frames"],fps=24,chunk_size=3)
    r={"case":case,"status":"PASS","proxy_shape":list(proxy.shape),"cover_shape":list(cover.shape),
       "metadata":info,"chunk_count":len(schedule),"chunk_prompt_all_original":all(s["prompt"]==meta["staticPrompt"] for s in schedule),
        "elapsed_cpu_seconds":time.perf_counter()-t}
    write(X/"reports"/f"eden_input_preflight_{case}.json",r)
    print(case,r["proxy_shape"],r["cover_shape"],info["spatial_transform"],"frames",info["num_frames"],"chunks",len(schedule),flush=True)
    del proxy,cover

