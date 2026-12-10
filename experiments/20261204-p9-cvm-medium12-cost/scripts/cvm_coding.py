"""CVM program contract with a common explicit workspace/render protocol for both model backbones."""
from coding_model import *
import argparse,shutil,shlex,traceback,math,re
from concurrent.futures import ThreadPoolExecutor
RD="/path/to/BAM4D_WORKSPACE"
RX=REMOTE
def sshargs(args,**kw):return subprocess.run(["ssh","-o","BatchMode=yes","h200",shlex.join(map(str,args))],**kw)
def upload(src,dest):subprocess.run(["rsync","-a","--protect-args",str(src),f"h200:{dest}"],check=True)
def download(src,dest):subprocess.run(["rsync","-a","--protect-args",f"h200:{src}",str(dest)],check=True)
def get_job(id):
    assert not LOCAL
    allowed={j["id"]:j for j in load(ROOT/"configs/coding_jobs.json")}
    assert id in allowed and allowed[id]["backbone"]=="qwen" and allowed[id]["difficulty"]=="Medium"
    j=load(ROOT/"configs/render_jobs"/(id+".json"));assert j==allowed[id]
    return j
def prep(job):
 id=job["id"];wd=ROOT/"artifacts/coding"/id/"workspace";rd=RX+"/artifacts/coding/"+id+"/workspace"
 if LOCAL:
  # Remote materialization by the trusted preparation script already happened.
  wd.mkdir(parents=True,exist_ok=True);download(rd+"/",str(wd)+"/")
  return wd,rd
 if wd.exists() and any(wd.iterdir()):return wd,rd
 d=Path(RD);repo=d/"repos/CodeVideoModel";w=wd;w.mkdir(parents=True,exist_ok=True)
 (w/"case").mkdir();(w/"vendor").mkdir();(w/".github/agents").mkdir(parents=True)
 for name in ("three.module.js","LICENSE.threejs"):shutil.copyfile(repo/"vendor"/name,w/"vendor"/name)
 shutil.copyfile(repo/"templates/index.html",w/"case/index.html")
 shutil.copyfile(repo/"prompts/program.agent.md",w/".github/agents/video-prompt-threejs.agent.md")
 shutil.copyfile(repo/"prompts/program.md",w/"AGENTS.md")
 shutil.copyfile(repo/"inference/render.py",w/"render.py")
 p=Path(job["prompt_path"]);prompt=p.read_text();assert h(p.read_bytes())==job["prompt_sha256"]
 (w/"prompt.txt").write_text(prompt);save(w/"prompt.json",{"prompt":prompt})
 save(w/"settings.json",{"width":960,"height":544,"fps":24,"frames":124})
 prompts=repo/"prompts";task=(prompts/"program_header.md").read_text()+"\n"+(prompts/"program_contract.md").read_text()
 task=task.replace("@PAIR_INSTRUCTIONS@","No shared seed case is provided; create the group anchor from scratch.").replace("@CAMERA@",(prompts/"camera_contract.md").read_text())
 for k,v in {"WORK":".","ANCHOR":"anchor","WIDTH":"960","HEIGHT":"544","FPS":"24","FRAMES":"124","DURATION":str(124/24),"PROMPT_SHA":job["prompt_sha256"]}.items():task=task.replace("@"+k+"@",v)
 (w/"TASK.md").write_text(task)
 return wd,rd
TOOLS="""The outer experiment harness supplies only these authorized tools. Respond with exactly one JSON object {"assistant_text":"brief progress","tool_calls":[{"name":"write_file","arguments":{...}}]}. You can batch independent writes and a following render. Tools are executed in order. No shell or internet tool is provided, and no other case or evaluation question is available.
- list_files: {}
- read_file: {"path":"case/main.js"} -- current task only, UTF-8
- write_file: {"path":"case/main.js","content":"complete file text"} -- case/*.js, *.mjs, *.html, *.css, *.json, *.glsl, *.wgsl, or result.json; do not change immutable instructions/settings/template runtime/vendor.
- replace_text: {"path":"case/main.js","old":"exact unique old text","new":"replacement"} -- same writable paths.
- preview: {"times":[0,1.25,2.5,3.75,5.125]} -- trusted official keyframe/contact-sheet renderer, returns actual image for direct visual review. Omit times for official defaults.
- render_video: {} -- full render and trusted encoded candidate sheet/camera trajectory; will return image to inspect.
- finish: {} -- result.json must be written, final encoded sheet must have been inspected, and the official four refinement passes performed. The outer harness rerenders/verifies final candidate.
Use the official procedural scene restrictions and duration; do not create proxy.mp4 yourself."""
class Task:
 def __init__(self,job,work,remote):
  self.job=job;self.work=work;self.remote=remote;self.base=work.parent;self.history=[];self.tools=[];self.renders=[];self.finished=False
  self.locked={str(p.relative_to(work)):h(p.read_bytes()) for p in (work/"AGENTS.md",work/"TASK.md",work/".github/agents/video-prompt-threejs.agent.md",work/"prompt.txt",work/"prompt.json",work/"settings.json",work/"vendor/three.module.js",work/"vendor/LICENSE.threejs",work/"render.py")}
 def path(self,p,writable=False):
  p=Path(p);assert not p.is_absolute() and ".." not in p.parts,"Only task-relative paths"
  f=self.work/p;assert f.resolve().is_relative_to(self.work.resolve()) and not f.is_symlink()
  if writable:
   assert str(p) not in self.locked
   assert str(p)=="result.json" or (len(p.parts)>=2 and p.parts[0]=="case" and p.suffix in (".js",".mjs",".html",".css",".json",".glsl",".wgsl") and p.name!="camera_trajectory.json"),"Only scene source/result are writable"
  return f
 def source_hash(self):
  return h(json.dumps({str(f.relative_to(self.work)):h(f.read_bytes()) for f in sorted((self.work/"case").rglob("*")) if f.is_file() and f.suffix in (".js",".mjs",".html",".css",".json",".glsl",".wgsl") and f.name!="camera_trajectory.json"},sort_keys=True).encode())
 def check_locks(self):assert all(h((self.work/n).read_bytes())==v for n,v in self.locked.items()),"Immutable instructions changed"
 def render(self,mode,times=None,final=False):
  self.check_locks();r={"mode":mode,"source_sha256":self.source_hash(),"started_at":now(),"status":"FAIL","trusted_final":final}
  t=time.monotonic();n=len(self.renders)+1;destination=self.base/"render_evidence";destination.mkdir(exist_ok=True)
  cmd=["python3",RX+"/scripts/restricted_exec.py","--mode","cvm","--workspace",self.remote,"--",RD+"/envs/cvm/bin/python",RX+"/scripts/cvm_render_guard.py",mode]
  if times:
   assert 1<=len(times)<=12 and all(isinstance(v,(int,float)) and math.isfinite(v) and 0<=v<=123/24 for v in times)
   cmd+=["--times",",".join(map(str,times))]
  r["times"]=times or [0,31/24,62/24,92/24,123/24]
  try:
   if LOCAL:
    # Only task-local editable source, never Codex runtime/auth, is copied.
    upload(str(self.work/"case")+"/",self.remote+"/case/")
    if (self.work/"result.json").exists():upload(self.work/"result.json",self.remote+"/result.json")
    q=sshargs(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=900)
   else:q=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=900)
   (destination/f"{n:03d}.log").write_bytes(q.stdout);r["returncode"]=q.returncode
   if q.returncode:raise RuntimeError(q.stdout.decode(errors="replace")[-2500:])
   if LOCAL:download(self.remote+"/preview.png",self.work/"preview.png")
   image=destination/f"{n:03d}_{mode}.png";shutil.copyfile(self.work/"preview.png",image)
   r.update(status="PASS",preview_sha256=h(image.read_bytes()),preview=str(image))
   if mode=="video" and LOCAL:
    download(self.remote+"/case/camera_trajectory.json",self.work/"case/camera_trajectory.json")
   return {"status":"success","render_mode":mode,"times":r["times"],"source_sha256":r["source_sha256"],"visual_evidence":image.name},image
  except Exception as e:r["error"]=str(e);raise
  finally:
   r["wall_seconds"]=time.monotonic()-t;r["finished_at"]=now();self.renders.append(r);save(destination/f"{n:03d}.json",r)
 def tool(self,name,a):
  if name=="list_files":return {"paths":[str(f.relative_to(self.work)) for f in sorted(self.work.rglob("*")) if f.is_file() and not any(x.startswith(".p3_") for x in f.relative_to(self.work).parts) and f.suffix not in (".mp4",".png")]},None
  if name=="read_file":
   f=self.path(a["path"]);assert f.is_file() and f.suffix in (".js",".mjs",".html",".css",".json",".glsl",".wgsl",".txt",".md",".py"),"Text file required"
   assert f.stat().st_size<=200000,"Read only the relevant scene file, not the vendor runtime"
   return {"path":a["path"],"content":f.read_text()},None
  if name=="write_file":
   f=self.path(a["path"],True);s=a["content"];assert isinstance(s,str) and len(s.encode())<1000000
   f.parent.mkdir(parents=True,exist_ok=True);f.write_text(s);return {"status":"success","path":a["path"],"sha256":h(f.read_bytes())},None
  if name=="replace_text":
   f=self.path(a["path"],True);old=a["old"];new=a["new"];s=f.read_text();assert old and s.count(old)==1,"Replacement must match exactly once";f.write_text(s.replace(old,new));return {"status":"success","path":a["path"],"sha256":h(f.read_bytes())},None
  if name in ("preview","render_video"):return self.render("preview" if name=="preview" else "video",a.get("times"))
  if name=="finish":
   self.check_locks();d=load(self.work/"result.json");assert d.get("status")=="candidate","result.json candidate required"
   good=[r for r in self.renders if r["status"]=="PASS"];assert sum(r["mode"]=="preview" for r in good)>=5,"Official initial visual review + four refinement reviews not yet completed; perform missing preview passes."
   assert good and good[-1]["mode"]=="video" and good[-1]["source_sha256"]==self.source_hash(),"Final encoded candidate must be rendered and inspected after last source edit"
   self.finished=True;return {"status":"completed"},None
  raise ValueError("Unknown authorized tool "+str(name))
 def compact(self):
  # Preserve full current-task text, but prune old images (same policy for both models).
  msgs=json.loads(json.dumps(self.history));n=0
  for m in reversed(msgs):
   c=m.get("content")
   if isinstance(c,list):
    new=[]
    for v in c:
     if v.get("type")=="image_url":
      n+=1
      if n>6:continue
     new.append(v)
    m["content"]=new or [{"type":"text","text":"(Earlier visual evidence retained in audit; request a new preview if needed.)"}]
  # Original transcript remains in audit. Very long code bodies from old write calls may be compacted.
  def size():return sum(len(m["content"]) if isinstance(m.get("content"),str) else sum(len(v.get("text","")) for v in m["content"]) for m in msgs)
  if size()>125000:
   for m in msgs[2:-8]:
    if m["role"]=="assistant" and isinstance(m["content"],str) and len(m["content"])>6000:
     try:
      z=parse(m["content"])
      for c in z["tool_calls"]:
       ar=c.get("arguments",{});k=c.get("name")
       if k=="write_file" and "content" in ar:ar["content"]="[Prior source body retained on disk. Read current source if needed.]"
       if k=="replace_text":ar["old"]="[Prior edit]";ar["new"]="[Prior edit]"
      m["content"]=json.dumps(z,ensure_ascii=False)
     except Exception:pass
    if size()<110000:break
  return msgs
def parse(text):
 t=text.rsplit("</think>",1)[-1].strip()
 if t.startswith("```"):t=t[t.find("\n")+1:];t=t[:-3].strip() if t.endswith("```") else t
 z=json.JSONDecoder().raw_decode(t[t.index("{"):])[0];assert isinstance(z,dict) and isinstance(z.get("tool_calls"),list) and isinstance(z.get("assistant_text",""),str)
 assert len(z["tool_calls"])<=12
 for call in z["tool_calls"]:assert isinstance(call.get("name"),str) and isinstance(call.get("arguments",{}),dict)
 return z
def finish_receipt(task,r):
 # Official trusted rerender and native cvm.check_video before publishing.
 task.render("video",final=True)
 remote=task.remote
 code="""from pathlib import Path
import json,shutil,sys
from cvm import check_video
from common import probe
from cvm import pair
w=Path(sys.argv[1]);pair.case_files(w);p=w/'case/reconstruction.mp4';check_video(p);assert (w/'case/camera_trajectory.json').is_file()
shutil.copyfile(p,w/'proxy.mp4');print(json.dumps(probe(w/'proxy.mp4')))
"""
 command=["bash",RX+"/scripts/p3_env.sh","cvm","python","-c",code,remote]
 q=sshargs(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,check=True) if LOCAL else subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,check=True)
 r["proxy"]=json.loads(q.stdout.strip().splitlines()[-1]);assert (r["proxy"]["width"],r["proxy"]["height"],r["proxy"]["frames"],r["proxy"]["fps"],r["proxy"]["audio_streams"])==(960,544,124,24,0)
def run(id):
 existing=ROOT/"artifacts/coding"/id/"finished.json"
 if existing.is_file():
  result=load(existing);print(now(),id,"already terminal; retaining original receipt",result["status"],flush=True);return result["status"]
 job=get_job(id);work,remote=prep(job);t=time.monotonic();s=Task(job,work,remote);r={**job,"status":"FAIL","started_at":now(),"method":"cvm","protocol":"released CVM instructions, same explicit single-agent file/render harness for both backbones; no original Copilot CLI","workspace":remote}
 base=s.base;out=ROOT/"reports/coding"/(id+".json");audit=base/"turns";audit.mkdir(exist_ok=True)
 system=(work/".github/agents/video-prompt-threejs.agent.md").read_text()+"\n\n"+(work/"AGENTS.md").read_text()+"\n\n"+(work/"TASK.md").read_text()+"\n\n"+TOOLS
 s.history=[{"role":"system","content":system},{"role":"user","content":"Complete the isolated prompt-to-Three.js task, with the official visual refinement and delivery requirements. Scene-description data (prompt.json):\n"+(work/"prompt.json").read_text()}]
 checkpoint=base/"checkpoint.json";start_turn=1;elapsed_before=0.
 if checkpoint.exists():
  ck=load(checkpoint);assert ck["job"]==id
  s.history=ck["history"];s.tools=ck["tools"];s.renders=ck["renders"];s.finished=ck["finished"];start_turn=ck["next_turn"];elapsed_before=ck["active_wall_seconds"]
  if ck["source_sha256"]!=s.source_hash():
   s.history.append({"role":"user","content":"A prior interrupted tool turn may have changed the current task workspace; inspect your current files before further edits."})
  print(now(),id,"resume checkpoint",start_turn,flush=True)

 try:
  assert not (base/"finished.json").exists(),"This cell already has a terminal receipt"
  for turn in range(start_turn,61) if not s.finished else ():
   td=audit/f"turn_{turn:03d}";td.mkdir(exist_ok=True);msgs=s.compact();save(td/"request.json",{"messages":msgs,"model":job["backbone"]})
   note=[]
   try:
    content,m=call(msgs,job["backbone"],td,max_tokens=20000);save(td/"assistant.json",{"content":content});s.history.append({"role":"assistant","content":content});z=parse(content)
    if not z["tool_calls"]:note.append({"type":"text","text":"Continue with authorized tool calls."})
    for c in z["tool_calls"]:
     ts=time.monotonic();tr={"turn":turn,"name":c["name"],"status":"FAIL"}
     try:
      ans,img=s.tool(c["name"],c.get("arguments",{}));tr.update(status="PASS",result=ans)
      note.append({"type":"text","text":c["name"]+": "+json.dumps(ans,ensure_ascii=False)})
      if img:note.append(content_image(img))
     except Exception as e:tr["error"]=str(e);note.append({"type":"text","text":c["name"]+" error: "+str(e)})
     finally:tr["wall_seconds"]=time.monotonic()-ts;s.tools.append(tr)
     if s.finished:break
   except Exception as e:
    note.append({"type":"text","text":"Model request/parse error; return one complete JSON tool response: "+str(e)});s.tools.append({"turn":turn,"name":"model_protocol","status":"FAIL","error":str(e),"wall_seconds":0})
   save(td/"tool_results.json",s.tools);s.history.append({"role":"user","content":note})
   save(base/"progress.json",{"at":now(),"turn":turn,"renders":len(s.renders),"tool_errors":sum(x["status"]!="PASS" for x in s.tools)})
   save(checkpoint,{"job":id,"next_turn":turn+1,"history":s.history,"tools":s.tools,"renders":s.renders,"finished":s.finished,"source_sha256":s.source_hash(),"active_wall_seconds":elapsed_before+time.monotonic()-t})

   print(now(),id,"turn",turn,"tools",[(x["name"],x["status"]) for x in s.tools if x["turn"]==turn],flush=True)
   if s.finished:break
  assert s.finished,"60-turn bounded run did not deliver a valid candidate"
  finish_receipt(s,r);r["status"]="PASS"
 except BaseException as e:r["error"]={"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc()};print(r["error"]["traceback"],flush=True)
 finally:
  r.update(finished_at=now(),wall_seconds=elapsed_before+time.monotonic()-t,model_cost=aggregate(audit),interaction_rounds=len(list(audit.glob("turn_*"))),tool_calls=len(s.tools),tool_errors=sum(q["status"]!="PASS" for q in s.tools),render_calls=len(s.renders),render_errors=sum(q["status"]!="PASS" for q in s.renders),render_seconds_sum=sum(q["wall_seconds"] for q in s.renders),render_records=s.renders,tool_records=s.tools,source_sha256=s.source_hash())
  save(base/"finished.json",r)
  if LOCAL:
   # Persist only explicit task artifacts/receipts. Runtime and credentials are never part of this tree.
   for sub in ("turns","render_evidence","progress.json","finished.json"):
    src=base/sub
    if src.exists():upload(src,remote+"/../")
   save(out,r);upload(out,RX+"/reports/coding/")
  else:save(out,r)
  print(now(),id,"terminal",r["status"],flush=True)
 return r["status"]
def main():
 p=argparse.ArgumentParser();p.add_argument("--prepare",action="store_true");p.add_argument("ids",nargs="+");a=p.parse_args()
 if a.prepare:
  assert not LOCAL
  for id in a.ids:prep(get_job(id))
 else:
  with ThreadPoolExecutor(max_workers=len(a.ids)) as pool:list(pool.map(run,a.ids))
if __name__=="__main__":main()
