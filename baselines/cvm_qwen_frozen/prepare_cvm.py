"""Freeze 12 Medium prompt-only CVM tasks and verify the actual CPU renderer."""
from common import *
import shutil,sys
P8=X.parent/"20261204-p8-v32-main20";P3=X.parent/"20261130-p3-baselines-e0"
def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    m=read(P8/"configs/scene_manifest.json");rows=[r for r in m["rows"] if r["difficulty"]=="Medium"];assert len(rows)==12
    jobs=[];hashes={}
    for r in rows:
        old=r["job"];p=X/"configs/prompts"/(r["pilot"]+".txt");p.parent.mkdir(parents=True,exist_ok=True)
        assert sha(old["prompt_path"])==old["prompt_sha256"];p.write_bytes(Path(old["prompt_path"]).read_bytes());assert sha(p)==old["prompt_sha256"]
        jid="p9__cvm__qwen__"+r["pilot"]
        j={"id":jid,"pilot":r["pilot"],"difficulty":"Medium","benchmark":r["benchmark"],"method":"cvm","backbone":"qwen","type":"ref","prompt_path":str(p),"prompt_sha256":sha(p),"seed":42}
        jobs.append(j);write(X/"configs/render_jobs"/(jid+".json"),j)
        hashes[old["prompt_path"]]=old["prompt_sha256"]
    write(X/"configs/coding_jobs.json",jobs);write(X/"configs/stage_spec.json",{"directory":X.name,"stage":"P9","method":"cvm_qwen_medium","planned":12,"old_arms_reused":0,"predecessor":P8.name})
    from cvm_coding import prep,get_job
    work={}
    repo=D/"repos/CodeVideoModel"
    for j in jobs:
        p,_=prep(get_job(j["id"]));assert (p/"prompt.txt").read_bytes()==Path(j["prompt_path"]).read_bytes()
        entries={str(f.relative_to(p)):sha(f) for f in p.rglob("*") if f.is_file()}
        work[j["id"]]=entries
    for p in (P3/"scripts/cvm_coding.py",P3/"scripts/cvm_render_guard.py",P3/"scripts/restricted_exec.py",P3/"scripts/qwen_coding_policy_v5.py",repo/"prompts/program.agent.md",repo/"prompts/program.md",repo/"prompts/program_header.md",repo/"prompts/program_contract.md",repo/"prompts/camera_contract.md",repo/"templates/index.html",repo/"vendor/three.module.js",repo/"inference/render.py"):
        hashes[str(p)]=sha(p)
    write(X/"configs/source_provenance.json",{"status":"PASS","at":now(),"source_hashes":hashes,"workspace_initial_hashes":work,"protocol":"Original CVM prompt + explicit P3 single agent tool loop: 60-turn bound, initial+4 official visual refinements, final encoded preview inspection and trusted rerender. Same final P3 Qwen coding parameters (medium, temperature1, top_p.95,top_k20, JSON; low only if identical request truncated). No benchmark questions/proxy/IR or other case visible to the agent. New renderer uses globally matched style image and H3 schedule."})
    # Non-benchmark CPU smoke of the exact constrained renderer and deterministic seek.
    ws=X/"artifacts/cpu_smoke/workspace";(ws/"case").mkdir(parents=True,exist_ok=True);(ws/"vendor").mkdir(exist_ok=True)
    shutil.copyfile(repo/"templates/index.html",ws/"case/index.html");shutil.copyfile(repo/"vendor/three.module.js",ws/"vendor/three.module.js")
    write(ws/"settings.json",{"width":960,"height":544,"fps":24,"frames":124})
    (ws/"case/main.js").write_text("""import * as THREE from '../vendor/three.module.js';
const scene=new THREE.Scene();scene.background=new THREE.Color(0xcbd5dc);
const c=new THREE.PerspectiveCamera(40,960/544,.1,100);c.position.set(0,2,7);c.lookAt(0,.5,0);
const r=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});r.setSize(960,544);document.body.append(r.domElement);
const ball=new THREE.Mesh(new THREE.SphereGeometry(.55,24,16),new THREE.MeshBasicMaterial({color:0x447799}));scene.add(ball);
window.reconstruction={seek(t){ball.position.set(Math.sin(t),.6,0);r.render(scene,c);},pause(){},getCameraState(){return {position:c.position.toArray(),quaternion:c.quaternion.toArray(),fov:c.fov}}};window.reconstruction.seek(0);""")
    t=time.perf_counter();command=["python3",str(X/"scripts/restricted_exec.py"),"--mode","cvm","--workspace",str(ws),"--",str(D/"envs/cvm/bin/python"),str(X/"scripts/cvm_render_guard.py"),"preview"]
    with (X/"logs/cpu_cvm_smoke.log").open("w") as out:r=subprocess.run(command,stdout=out,stderr=subprocess.STDOUT,timeout=180,env={**os.environ,"CUDA_VISIBLE_DEVICES":""})
    assert r.returncode==0,(X/"logs/cpu_cvm_smoke.log").read_text()[-3500:]
    assert (ws/"preview.png").is_file()
    from PIL import Image
    im=Image.open(ws/"preview.png");assert im.width==1600
    # Import-only test for exact model transport, no model calls.
    from coding_model import LOCAL,REMOTE
    assert not LOCAL and REMOTE==str(X)
    write(X/"reports/cpu_coding_ready.json",{"status":"PASS","at":now(),"prompt_jobs":12,"cpu_smoke_seconds":time.perf_counter()-t,"preview_sha256":sha(ws/"preview.png"),"scope":"synthetic tool smoke only; no benchmark model calls","source_provenance_sha256":sha(X/"configs/source_provenance.json")})
    print("CVM_CPU_READY 12",flush=True)
if __name__=="__main__":main()
