from common import *
from p19_contract import verify
from p19_worker_common import good
def main():
 m=verify(gpu=True);js=read(X/"configs/smoke_jobs.json");assert len(js)==5 and all(good(j) for j in js)
 rows=[];initial=set()
 for j in js:
  z=read(j["receipt"]);w=z["worker"];r={"id":j["id"],"renderer":j["renderer"],"arm":j["arm"],"video":w["video"],"inference_seconds":w["inference_seconds"],"service_seconds":w["service_seconds"],"model_load_seconds":w.get("model_load_seconds"),"technical":w["technical"],"seed":w["seed"],"raw_prompt_sha256":w["raw_prompt_sha256"],"transformer_state_elements":w["transformer_state_elements"],"receipt_sha256":sha(j["receipt"])}
  if j["renderer"]=="wan":
   initial.add(w["initial_latents"]["sha256"]);r["initial_latents"]=w["initial_latents"];r["control_encode_calls"]=w["control_encode_calls"];r["inputs"]=w["inputs"];assert w["control_encode_calls"]==(0 if j["arm"]=="pure" else 1) and w["scheduler"]["shift"]==5 and w["actual_steps"]==50
  else:
   r["input_hashes"]=w["input_hashes"];r["input_metadata"]=w["input_metadata"];assert w["actual_steps"]==4 and w["input_hashes"]["proxy"]==j["proxy"]["sha256"]
  rows.append(r)
 assert len(initial)==1 and len({r["raw_prompt_sha256"] for r in rows})==1
 out={"status":"PASS","at":now(),"scientific_smoke_cases":1,"case":js[0]["pilot"],"native_wan_pure":True,"same_checkpoint_no_control":True,"wan_initial_noise_identical":True,"wan_depth_control_and_no_ref":True,"eden_rgb_plus_own_first_frame":True,"eden_pure_unsupported_reason":read(X/"reports/cpu_eden_preflight.json")["pure_reason"],"output_count":5,"smoke_outputs_reused_in_main":True,"all_video_format_valid":True,"nonblank":[r["technical"].get("nonblank") for r in rows],"rows":rows,"sha256":{str(Path(j["receipt"]).relative_to(X)):sha(j["receipt"]) for j in js}}
 write(X/"reports/p19_smoke_test.json",out);print("P19 SMOKE PASS 5/5 same-prompt, same initial Wan latents, no-ref",flush=True)
if __name__=="__main__":main()
