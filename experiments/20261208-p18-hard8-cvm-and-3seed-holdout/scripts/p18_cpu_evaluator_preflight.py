from common import *
from p18_contract import verify
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 m=verify()
 import torch
 assert not torch.cuda.is_available()
 # Fail before GPU if either frozen evaluator has a missing dependency.
 import p6_objective_eval,objective_worker,calibrated_matching,sensitivity,p6_vlm_eval,vlm_follow,evaluate_p3,p5_eval_common
 assert set(p5_eval_common.PILOTS)=={x["id"] for x in m["hard"]+m["holdout"]}
 for c in m["hard"]:
  h=evaluate_p3.PILOTS[c["id"]];assert sha(h["entry_path"])==h["entry_sha256"]==c["entry_sha256"]
 assert set(read(X/"configs/evaluation_adapter.json")["phygen_explicit"])=={c["id"] for c in m["hard"] if c["benchmark"]=="PhyGen"}
 c=m["holdout"][0];v=read(c["seed42_pure_run"]["path"])["worker"]["video"]
 for n in (8,16):idx,rgb=p5_eval_common.sample({},v,n);assert len(idx)==n and rgb.shape==(n,544,960,3)
 write(X/"reports/cpu_evaluator_preflight.json",{"status":"PASS","at":now(),"imported_frozen_evaluators":True,"exact_hard_manifest_adapter":True,"exact_medium_manifest":True,"source_adapter_sha256":sha(X/"configs/evaluation_adapter.json"),"source_video_sha256":v["sha256"],"sample_frames":[8,16],"gpu_used":False,"model_calls":0})
 print("P18 CPU evaluator import and decoding PASS",flush=True)
if __name__=="__main__":main()
