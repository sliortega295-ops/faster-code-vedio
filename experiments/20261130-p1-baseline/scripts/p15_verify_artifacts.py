from p15_common import *
from cvm import check_video
proto=read(C15/"protocol.json")
assert sha(X/"reports/p1_summary.json")==proto["p1_summary_sha256"]
assert sha(X/"configs/case_inputs.json")==proto["p1_case_inputs_sha256"]
assert sha(LORA)==proto["checkpoint_sha256"]
inputs=read(X/"configs/case_inputs.json");rows=[]
for j in jobs15():
    r=read(R15/(j["id"]+".json"));assert r["status"]=="PASS"
    w=r["worker"];assert w["steps"]==8 and w["seed"]==42 and w["keep_steps"]==j["keep"]
    assert w["lora_sha256"]==EXPECTED_SHA and w["lora_validation"]["loaded_tensors"]==624 and w["lora_validation"]["loaded_modules"]==312
    assert w["lora_validation"]["all_tensor_values_equal_after_dtype_cast"] and w["lora_validation"]["effective_scale"]==0.0625
    assert w["lora_validation"]["active_partition"]=="transformer_ref"
    cond=[q["condition"] for q in w["step_trace"]]
    assert cond==["full"]*j["keep"]+["base"]*(8-j["keep"]),cond
    assert w["scheduler"]["video_shift"]==12 and w["scheduler"]["audio_shift"]==3
    assert len(w["scheduler"]["video_timesteps"])==len(w["scheduler"]["audio_timesteps"])==8
    assert len(w["scheduler"]["video_sigmas"])==len(w["scheduler"]["audio_sigmas"])==9
    assert w["scheduler"]["video_sigmas"][-1]==w["scheduler"]["audio_sigmas"][-1]==0
    original=inputs[j["case"]]
    for role in ("proxy","original_proxy","reference","prompt"):
        expected=original[{"proxy":"h3_proxy","original_proxy":"official_proxy"}.get(role,role)]
        assert w["inputs"][role]["sha256"]==expected["sha256"] and sha(expected["path"])==expected["sha256"]
    p=Path(w["video"]["path"]);check_video(p,audio=True);v=probe(p)
    assert v["sha256"]==w["video"]["sha256"]
    rows.append({"job":j["id"],"status":"PASS","lora_tensors":624,"nfe":8,"condition_trace":cond,"video":v})
    print(j["id"],"PASS",cond,flush=True)
write(R15/"artifact_audit.json",{"status":"PASS","at":now(),"rows":rows,"p1_frozen":True})

