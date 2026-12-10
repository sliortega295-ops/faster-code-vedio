from common import *
from unittest.mock import patch
import gpu_helpers as gh
def main():
 p=X/"configs/execution_contract.json";a=read(p);root=X/"artifacts/engineering_recovery/attempt01"
 c=read(root/"reports/cleanup.json");t=read(root/"reports/phase_b_terminal.json")
 assert c["status"]=="PASS" and not c["live_owned"] and t["generation_passed"]==0
 # Unit-test a strict first admission followed by harmless own initialization
 # jitter versus an explicit foreign claim. No live GPU call in these tests.
 card=1;u="GPU-test";os.environ["CUDA_VISIBLE_DEVICES"]=str(card)
 def snap(mem,apps=(),util=0):return dict(gpus=[dict(index=card,uuid=u,used_mib=mem,util_pct=util)],compute_apps=[dict(uuid=u,pid=x,used_mib=mem) for x in apps],unreadable_cards=[])
 exact=snap(0);small=snap(4)
 with patch.object(gh,"snapshot",side_effect=[small,exact]),patch.object(gh.time,"sleep"):
  first=gh.admit(card)
 assert first==exact
 with patch.object(gh,"snapshot",return_value=small):
  assert gh.admit(card,allow_own=True,initial_proof=first)==small
 with patch.object(gh,"snapshot",return_value=snap(1,[9999999])):
  try:gh.admit(card,allow_own=True,initial_proof=first);raise AssertionError("foreign PID not yielded")
  except SystemExit as e:assert e.code==75
 with patch.object(gh,"snapshot",return_value=snap(32)):
  try:gh.admit(card,allow_own=True,initial_proof=first);raise AssertionError("unattributed large allocation not yielded")
  except SystemExit as e:assert e.code==75
 os.environ["CUDA_VISIBLE_DEVICES"]=""
 changes={}
 for key,old in a["implementation_hashes"].items():
  new=sha(key)
  if old!=new:changes[key]=dict(old=old,new=new)
 allowed={"controller.py","gpu_helpers.py","resident_h3.py","detect_worker.py","report.py"}
 assert {Path(k).name for k in changes}==allowed,changes
 assert sha(X/"configs/analysis_plan.json")==a["analysis_plan_sha256"] and sha(X/"configs/p10_manifest.json")==a["manifest_sha256"]
 assert all(sha(p)==h for p,h in a["cpu_preflight_hashes"].items())
 z=dict(**a);z["implementation_hashes"]={k:sha(k) for k in a["implementation_hashes"]};z["base_contract_sha256"]=sha(p)
 z["amendment"]=dict(at=now(),before_any_generated_output=True,reason="Worker imports after strict first admission produced processless 1–4 MiB driver initialization; early guard exited; distinguish post-admission own jitter, reject every actual foreign PID. Also fix dead-root identity reaping and stale monitoring samples; JSON NumPy scalar serialization in missing-output report dry run.",changes=changes,attempt1_cleanup_sha256=sha(root/"reports/cleanup.json"),unit_tests="PASS; mocked strict first/4MiB boot/1MiB foreign/32MiB unexplained")
 out=X/"configs/execution_contract_effective.json";assert not out.exists();write(out,z)
 print("SAFETY_AMENDMENT PASS",sha(out),flush=True)
if __name__=="__main__":main()
