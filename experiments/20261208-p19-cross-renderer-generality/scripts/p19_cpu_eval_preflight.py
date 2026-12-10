from common import *
from p19_contract import verify
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 m=verify()
 import torch
 import p6_objective_eval,objective_worker,calibrated_matching,sensitivity,p6_vlm_eval,vlm_follow,p5_eval_common,evaluate_p3
 assert not torch.cuda.is_available() and len(p5_eval_common.PILOTS)==18
 j=next(j for j in read(X/"configs/smoke_jobs.json") if j["renderer"]=="wan" and j["arm"]=="cvm")
 v=j["depth"];a,b=p5_eval_common.sample(j,v,16);assert b.shape==(16,480,832,3) and a[0]==0 and a[-1]==80
 j1=next(j for j in read(X/"configs/smoke_jobs.json") if j["renderer"]=="eden");a,b=p5_eval_common.sample(j1,j1["proxy"],8);assert b.shape==(8,544,960,3)
 # P7's native fps text labels, not hard-coded H3 24fps.
 assert "i/v['fps']" in (X/"scripts/vlm_follow.py").read_text()
 write(X/"reports/cpu_eval_preflight.json",{"status":"PASS","at":now(),"native_fps_labels":True,"no_rubric_metric_threshold_modification":True,"unique_evaluation_tasks":18,"wan_sample_shape":[16,480,832,3],"eden_source_sample_shape":[8,544,960,3],"imports":True,"no_gpu":True})
 print("P19 frozen evaluator native size/FPS CPU PASS",flush=True)
if __name__=="__main__":main()
