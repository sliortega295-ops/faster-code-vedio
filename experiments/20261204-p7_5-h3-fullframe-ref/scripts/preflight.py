from common import *
from freeze_inputs import verify_frozen
from PIL import Image,ImageDraw,ImageFont
import sys
def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    f=verify_frozen()
    # Complete CPU tests, including identity-safe termination of two dummy sleep
    # processes, real decoded-frame replay, and import-only frozen evaluators.
    t=time.perf_counter();log=X/"logs/cpu_unit_tests.log"
    cmd=[sys.executable,str(X/"tests/test_cpu.py")]
    with log.open("w") as out:r=subprocess.run(cmd,cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":""},stdout=out,stderr=subprocess.STDOUT,timeout=420)
    z={"status":"FAIL","at":now(),"unit_tests_exit":r.returncode,"unit_tests_seconds":time.perf_counter()-t,"log":str(log)}
    write(X/"reports/cpu_preflight.json",z)
    assert r.returncode==0,log.read_text()[-5000:]
    # Test Qwen environment identity without starting vLLM or touching a GPU.
    qcmd=["bash",str(X/"scripts/p4_env.sh"),"qwen","python","-c","import importlib.metadata as m,torch; import vllm; from vllm.entrypoints.cli.main import main; assert torch.cuda.device_count()==0 and not torch.cuda.is_initialized(); print('vllm',m.version('vllm'),'torch',torch.__version__,'CPU_ONLY')"]
    qlog=X/"logs/qwen_cpu_import.log"
    with qlog.open("w") as o:q=subprocess.run(qcmd,cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":""},stdout=o,stderr=subprocess.STDOUT,timeout=180)
    assert q.returncode==0,qlog.read_text()[-5000:]
    # Visual receipt: original middle frames versus exactly the old mosaic inputs.
    out=X/"artifacts/figures";out.mkdir(parents=True,exist_ok=True)
    w,h=320,182;im=Image.new("RGB",(760,75+len(f["frames"])*214),"#f4f7fb");d=ImageDraw.Draw(im)
    try:font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",16)
    except OSError:font=ImageFont.load_default()
    d.text((12,10),"P7.5 CPU input verification — exact frame 62 (no transforms)",font=font,fill="#20314a")
    d.text((12,42),"Frozen mosaic (P6.5)",font=font,fill="#20314a");d.text((388,42),"New complete RGB reference",font=font,fill="#20314a")
    for i,r in enumerate(f["frames"]):
        y=72+i*214;old=next(z for z in f["job_equivalence"] if z["pilot"]==r["pilot"])["old_job"]["style_ref"]["path"]
        d.text((12,y),r["pilot"]+" · "+r["difficulty"],font=font,fill="#20314a")
        for xx,p in ((12,old),(388,r["reference"]["path"])):
            a=Image.open(p).convert("RGB").resize((w,h),Image.Resampling.LANCZOS);im.paste(a,(xx,y+23))
    im.save(out/"p75_reference_inputs.png",optimize=True)
    from build_report import build
    summary=build("CPU_READY_WAITING",make_figures=False,verify_sources=False)
    assert summary["verification"]["delivered"]==0 and summary["only_new_jobs"]==8
    scripts=sorted((X/"scripts").glob("*.py"))+sorted((X/"scripts").glob("*.sh"))+sorted((X/"tests").glob("*.py"))
    z.update(status="PASS",at=now(),reference_images=8,old_videos_verified=24,frozen_source_files=len(f["source_hashes"]),frozen_local_files=len(f["local_hashes"]),unit_tests_log_sha256=sha(log),qwen_import_exit=q.returncode,qwen_import=qlog.read_text().splitlines()[-1],
        visible_gpu_count=0,excluded_cards=[6],validated_script_hashes={str(p.relative_to(X)):sha(p) for p in scripts},initial_report_sha256=sha(X/"reports/p7_5_report.md"))
    write(X/"reports/cpu_preflight.json",z);print("CPU_PREFLIGHT_PASS",json.dumps({k:z[k] for k in ("status","reference_images","old_videos_verified","frozen_source_files","qwen_import","unit_tests_exit")}),flush=True)
if __name__=="__main__":main()
