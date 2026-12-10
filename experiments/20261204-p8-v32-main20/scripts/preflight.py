from common import *
from freeze_inputs import verify_frozen
import sys
def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    f=verify_frozen()
    log=X/"logs/cpu_unit_tests.log"
    with log.open("w") as out:q=subprocess.run([sys.executable,str(X/"tests/test_stage.py")],stdout=out,stderr=subprocess.STDOUT,env={**os.environ,"CUDA_VISIBLE_DEVICES":""},cwd=X,timeout=420)
    assert q.returncode==0,log.read_text()[-4000:]
    from build_report import build
    draft=build("CPU_READY",False,False)
    assert draft["verification"]["planned"]==f["planned_new"]
    scripts=sorted((X/"scripts").glob("*.py"))+sorted((X/"scripts").glob("*.sh"))+sorted((X/"scripts").glob("*.js"))+sorted((X/"tests").glob("*.py"))
    write(X/"reports/cpu_preflight.json",{"status":"PASS","at":now(),"unit_tests_exit":0,"unit_tests_log_sha256":sha(log),"planned":f["planned_new"],"validated_script_hashes":{str(p.relative_to(X)):sha(p) for p in scripts},"gpu_visible":"","excluded_cards":[6]})
    print("CPU_PREFLIGHT_PASS",f["planned_new"],flush=True)
if __name__=="__main__":main()
