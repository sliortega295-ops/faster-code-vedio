"""Exact P9 restricted renderer preflight on an independent synthetic scene."""
from common import *
from p16_contract import verify
import shutil,ast,sys
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 verify();w=X/"artifacts/cpu_cvm_smoke/workspace";(w/"case").mkdir(parents=True,exist_ok=True);(w/"vendor").mkdir(exist_ok=True)
 repo=D/"repos/CodeVideoModel"
 for src,dst in [(repo/"templates/index.html",w/"case/index.html"),(repo/"vendor/three.module.js",w/"vendor/three.module.js")]:shutil.copy2(src,dst)
 write(w/"settings.json",{"width":960,"height":544,"fps":24,"frames":124})
 # Exact P9 synthetic scene source, extracted from its frozen prep script.
 src=X/"cvm_p9/prepare_cvm.py";tree=ast.parse(src.read_text())
 candidates=[n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str) and "window.reconstruction={seek(t)" in n.value]
 assert len(candidates)==1
 (w/"case/main.js").write_text(candidates[0])
 records=[]
 for mode in ("preview","video"):
  cmd=["python3",str(X/"scripts/restricted_exec.py"),"--mode","cvm","--workspace",str(w),"--",str(D/"envs/cvm/bin/python"),str(X/"scripts/cvm_render_guard.py"),mode]
  t=time.perf_counter()
  p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=280,env={**os.environ,"CUDA_VISIBLE_DEVICES":"","PYTHONDONTWRITEBYTECODE":"1"},cwd=X)
  (X/"logs"/f"cpu_cvm_{mode}.log").write_bytes(p.stdout)
  assert p.returncode==0,p.stdout.decode(errors="replace")[-2000:]
  records.append({"mode":mode,"status":"PASS","seconds":time.perf_counter()-t,"preview_sha256":sha(w/"preview.png")})
 p=w/"case/reconstruction.mp4";v=probe(p);check_shape(v);assert v["audio_streams"]==0
 from cvm import check_video
 check_video(p)
 # Exact P9 final receipt's core helper semantics also match the common
 # helper available to its unchanged inline final-validation command.
 def fun(p,name):
  return ast.dump(next(n for n in ast.parse(p.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name),include_attributes=False)
 assert fun(X/"scripts/common.py","probe")==fun(X/"cvm_p9/common.py","probe")
 write(X/"reports/cpu_cvm_preflight.json",{"status":"PASS","at":now(),"records":records,"synthetic_video":v,"actual_cpu_only":True,"no_model_calls":True,"frozen_p9_tool_source_sha256":sha(X/"cvm_p9/cvm_coding.py"),"probe_semantics_exact":True,"restricted_render_guard_sha256":sha(X/"scripts/cvm_render_guard.py")})
 print("P16 exact P9 preview/full video CPU preflight PASS",flush=True)
if __name__=="__main__":main()
