from common import *
from p19_contract import verify
import struct,math
def count(path):
 with open(path,"rb") as f:n=struct.unpack("<Q",f.read(8))[0];assert n<100*2**20;z=json.loads(f.read(n))
 return sum(math.prod(v["shape"]) for k,v in z.items() if k!="__metadata__")
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 m=verify();R=X/"reports";cks={n:read(R/(n+".json")) for n in ("depth_done","p19_depth_polarity","cpu_input_preparation","cpu_fun_preflight","cpu_eden_preflight","cpu_eval_preflight")}
 assert all(v["status"]=="PASS" for v in cks.values()) and cks["depth_done"]["passed"]==21 and not cks["cpu_eden_preflight"]["native_pure_supported"] and cks["cpu_fun_preflight"]["native_zero_control_branch"]
 params={"Wan":count(D/"models/Wan2.1-Fun-1.3B-Control/diffusion_pytorch_model.safetensors"),"Eden":count(D/"models/EdenLive/dit-5b/diffusion_pytorch_model.safetensors")}
 assert all(v==m["model_parameters"][k] for k,v in params.items()),params
 from owned_process import classify_guard
 assert ALLOWED==(1,2,3,4,5,7) and classify_guard({"gpu":{"index":4,"used_mib":10,"util_pct":0},"foreign_apps":[{"pid":12345}],"wrong_device_own":[],"unexplained_nonzero":False},0)[0]=="YIELD_FOREIGN"
 from gpu_helpers import snapshot
 for i in range(5):
  try:snap=snapshot();break
  except RuntimeError:
   if i==4:raise
   time.sleep(2)
 for f in (X/"scripts").glob("*.py"):compile(f.read_text(),str(f),"exec")
 for f in (X/"scripts").glob("*.sh"):subprocess.run(["bash","-n",str(f)],check=True)
 rs=[read(q["path"]) for q in cks["depth_done"]["receipts"]]
 rgb=[v for q in rs for v in q["rgb_parity"]]
 out={"status":"PASS","at":now(),"no_model_calls":True,"no_gpu":True,"depth":cks["depth_done"],"depth_historical_rgb_max_frame_mae":max(v["historical_encoded_rgb_mae"] for v in rgb),"depth_measurement_rgb_max_frame_mae":max(v["rgb_difference_with_measurement_mae"] for v in rgb),"native_wan_none":cks["cpu_fun_preflight"]["native_zero_control_branch"],"eden_pure_supported":False,"params_from_actual_safetensors_header":params,"preflight_sources":{n:sha(R/(n+".json")) for n in cks},"snapshot":snap,"foreign_guard_test":"PASS"}
 write(R/"cpu_preflight.json",out)
 fs=[f for f in (X/"scripts").iterdir() if f.is_file()]+[f for f in (X/"configs").rglob("*") if f.is_file()]+[f for d in ("artifacts/inputs","artifacts/eden_inputs") for f in (X/d).rglob("*") if f.is_file()]
 fs.extend([Path(r["path"]) for r in cks["depth_done"]["receipts"]]);fs.extend([Path(q["depth"]["path"]) for q in rs]);fs.extend([R/(n+".json") for n in cks])
 ec={"status":"PASS","at":now(),"manifest_sha256":sha(X/"configs/p19_manifest.json"),"cpu_preflight_sha256":sha(R/"cpu_preflight.json"),"sha256":{str(f.relative_to(X)):sha(f) for f in fs},"zero_new_coding":True,"frozen_before_gpu":True}
 write(R/"p19_execution_contract.json",ec);verify(gpu=True);print("P19 CPU ADMISSION PASS",len(ec["sha256"]),"files",params,flush=True)
if __name__=="__main__":main()
