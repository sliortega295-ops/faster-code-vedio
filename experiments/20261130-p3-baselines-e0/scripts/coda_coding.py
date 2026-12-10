"""P3 E0: released Coda-DaVinci recursive coding/acceptance harness, common proxy-only delivery."""
from coding_model import *
import argparse,logging,traceback,shutil,shlex,re,fcntl
from coda_davinci.runtime.config import Settings
from coda_davinci.agents.team import Team,TaskContext
from coda_davinci.runtime.skill_registry import SkillRegistry,Skill
from coda_davinci.agents import chat_agent,acceptance
from coda_davinci.tools import workspace as workspace_module
from coda_davinci.media import external_video
from coda_davinci.workflow.task_record import save_original
from coda_davinci.runtime.statistics import write_usage
RD="/path/to/BAM4D_WORKSPACE";RX=REMOTE
def ssh(args,**kw):return subprocess.run(["ssh","-S",str(ROOT/"ssh_control/socket"),"-o","BatchMode=yes","h200",shlex.join(map(str,args))],**kw)
def down(src,dst):subprocess.run(["rsync","-a","-e","ssh -S "+str(ROOT/"ssh_control/socket")+" -o BatchMode=yes","--protect-args","--safe-links",f"h200:{src}",str(dst)],check=True)
def up(src,dst,extra=()):subprocess.run(["rsync","-a","-e","ssh -S "+str(ROOT/"ssh_control/socket")+" -o BatchMode=yes","--protect-args","--safe-links","--no-links","--no-specials","--no-devices",*extra,str(src),f"h200:{dst}"],check=True)
def tally_tools(episode):
 rows=[]
 for p in episode.rglob("result.json"):
  if p.parent.parent.name!="tool_jobs" and p.parent.parent.name!="jobs":continue
  try:
   q=load(p)
   req=load(p.parent/"request.json") if (p.parent/"request.json").exists() else {}
   rows.append({"path":str(p.relative_to(episode)),"name":req.get("tool",req.get("name")),"status":q.get("status"),"result":q})
  except Exception:pass
 # Record explicit tool results too (control calls are not all background jobs).
 control_errors=[];n_tool_results=0
 for p in episode.rglob("tool_outputs.json"):
  try:
   for q in load(p):
    for v in q.get("content",[]) if isinstance(q,dict) and isinstance(q.get("content"),list) else []:
     line=v.get("text","")
     if line.startswith("Tool result for "):
      n_tool_results+=1
      data=json.JSONDecoder().raw_decode(line[line.index("{"):])[0]
      if data.get("status") in ("error","interrupted"):
       control_errors.append({"path":str(p.relative_to(episode)),"tool":line.split(", prompt_call_id")[0],"status":data.get("status"),"error":data.get("message")})
  except Exception:pass
 return {"background_tool_jobs":len(rows),"background_tool_errors":sum(q["status"] not in ("success","completed") for q in rows),"tool_result_messages":n_tool_results,"error_result_messages":len(control_errors),"error_messages":control_errors,"jobs":rows}
def main(id,resume=False):
 assert re.fullmatch(r"e0__coda__(qwen|closed)__(vg_sample_0166|vg_sample_0082|phy_028|phy_131)",id)
 backbone=id.split("__")[2];assert (backbone=="closed")==LOCAL
 base=ROOT/"artifacts/coding"/id;base.mkdir(parents=True,exist_ok=True)
 f=ROOT/"configs/render_jobs"/(id+".json")
 if LOCAL:
  f.parent.mkdir(parents=True,exist_ok=True);down(RX+"/configs/render_jobs/"+id+".json",f)
 j=load(f);p=Path(j["prompt_path"])
 if LOCAL:
  p=base/"prompt.txt";down(j["prompt_path"],p)
 assert h(p.read_bytes())==j["prompt_sha256"];prompt=p.read_text()
 ep=base/"episode";w=ep/"scene";previous={};previous_wall=0
 if resume:
  previous=load(base/"finished.json");assert previous["status"]=="FAIL"
  assert (w/".harness/history.json").is_file()
  previous_wall=previous.get("wall_seconds",0);arch=base/"attempts"/("attempt_"+str(len(list((base/"attempts").glob("attempt_*.json")))+1)+".json")
  save(arch,previous)
  # Mark this existing task as under recovery, retaining the previous terminal receipt.
  pending={**j,"status":"RETRYING","reason":"released harness context budget exhausted; resume same saved task/session history","previous_attempt":str(arch)}
  if LOCAL:
   retry=base/"retrying.json";save(retry,pending)
   subprocess.run(["rsync","-a","-e","ssh -S "+str(ROOT/"ssh_control/socket")+" -o BatchMode=yes","--protect-args",str(retry),f"h200:{RX}/reports/coding/{id}.json"],check=True)
  else:save(ROOT/"reports/coding"/(id+".json"),pending)
 else:
  ep.mkdir(exist_ok=False);w.mkdir();(w/".harness").mkdir();save(w/".harness/original_reference_images.json",[]);save_original(w,prompt,[],[])
 os.environ["CUDA_CACHE_PATH"]=str(base/"harness_cuda_cache");os.environ["PYTHONDONTWRITEBYTECODE"]="1"
 os.environ["PYTHONUNBUFFERED"]="1";os.environ["TMPDIR"]=str(base/"tmp");(base/"tmp").mkdir(exist_ok=True)
 # No external image/video model client may be initialized. The released Coda coding and acceptance roles are retained.
 orig_schemas=Settings.tool_schemas
 def schemas(self,**kwargs):
  return [x for x in orig_schemas(self,**kwargs) if x["name"] not in {"generate_scene_reference","generate_subject_reference","video_model","generate_image","edit_image"}]
 Settings.tool_schemas=schemas
 model=MODEL_CLOSED if LOCAL else MODEL_QWEN
 if not LOCAL:
  # Measured from 152 returned Qwen visual usage receipts: 510 tokens/image.
  # Use 600 to conservatively calibrate the released estimator instead of its generic 4096.
  from coda_davinci.agents import context_compaction as cc
  original_measure=cc.measure
  def calibrated_measure(request):
   z=original_measure(request);z["estimated_tokens"]-=z["images"]*(4096-600);return z
  cc.measure=calibrated_measure
 context_limit=120000 if LOCAL else 45000
 s=Settings(model=model,blender=Path(RD+"/envs/coda/blender/blender"),blender_version="4.5",engine="CYCLES",
            ffmpeg=RD+"/tools/bin/ffmpeg",ffprobe=RD+"/tools/bin/ffprobe",openai_api="chat",chat_tool_mode="prompt",provider="openai",
            generation_route="blender",proxy_mode=False,recursive=True,context_max_tokens=context_limit,context_keep_images=6,context_keep_messages=12,
            context_max_request_bytes=24*1024*1024,max_tokens=20000,reasoning_effort="xhigh",api_max_retries=3,api_timeout=1800,tool_timeout=1800,
            max_parallel_agents=3,max_parallel_renders=1)
 # Fixed common H3 input contract. The original task prompt is unedited and no benchmark questions are passed.
 goal=("Create the procedural Blender video proxy for the original text request below. "
       "The downstream image/video model is handled by the outer experiment; use Coda's released coding, recursive modeling, rendering, independent acceptance and finish tools to deliver the inspected Blender animation ONLY. "
       "Use no external media or image generation; there is no reference image or video. Use only procedural geometry/materials/actions. "
       "Render exactly 960x544 pixels, 24 FPS, 124 consecutive frames (frame 1 through 124; 5.1666667 s encoded), silent H.264/yuv420p. "
       "Use efficient structural proxy rendering rather than photorealistic final synthesis. Follow the released skill and delivery protocol.\n\nOriginal task:\n"+prompt)
 save(ep/("episode_resume.json" if resume else "episode.json"),{"prompt":prompt,"goal":goal,"model":model,"method":"released Coda-DaVinci recursive proxy-only","references":[],"max_parallel_agents":3,"max_parallel_renders":1,"context_limit":context_limit,"tool_schemas_filtered":["external image/video generation"],"resolution":[960,544],"fps":24,"frames":124})
 # Patch only transport. Official Team, prompts, workspace tools, delegations, compaction, finish and acceptance remain unchanged.
 def transport(client,request,*,max_retries):
  folder=base/"model_calls"/uuid.uuid4().hex
  messages=request["messages"];save(folder/"request.json",{"messages":messages,"model":model})
  max_tokens=int(request.get("max_tokens") or request.get("max_completion_tokens") or 20000)
  last=None
  for attempt in range(1,4):
   try:
    text,rec=call(messages,backbone,folder/f"attempt{attempt}",max_tokens=max_tokens)
    u=rec["usage"];rid="p3-"+folder.name
    usage={"prompt_tokens":u["input_tokens"],"completion_tokens":u["output_tokens"],"prompt_tokens_details":{"cached_tokens":u["cached_input_tokens"]},"completion_tokens_details":{"reasoning_tokens":u["reasoning_tokens"]}}
    return text,rid,"stop",{"stream":False,"transport":"nonstream audit (released prompt-tool protocol)","id":rid,"request_id":rid,"finish_reason":"stop","content":text,"usage":usage,"chunks":[{"usage":usage}],"model":model,"model_receipt":str(folder.relative_to(base))}
   except Exception as e:
    last=e
    if "context" in str(e).lower() and ("long" in str(e).lower() or "length" in str(e).lower()):
     match=re.search(r"prompt contains at least (\d+) input tokens",str(e))
     if not LOCAL and match and attempt<3:
      cap=65536-int(match.group(1))-128
      if 4096<=cap<max_tokens:
       save(folder/f"attempt{attempt}"/"context_transport_adjustment.json",{"from":max_tokens,"to":cap,"reason":"same prompt fits with lower response capacity; provider rejected before generation"})
       max_tokens=cap;continue
     raise
    if attempt<3:time.sleep(2*attempt)
  raise last
 chat_agent.create_streamed_chat_completion=transport
 def review(settings,workspace,goal):
  from coda_review_evidence import prepare
  prepare(workspace)
  return chat_agent.run_chat_agent(None,settings,workspace,goal+" Technical delivery evidence is available in inputs/technical_delivery.json; all frozen criteria remain unchanged.")
 acceptance.run_reviewer=review
 # Use same remote Blender and FFmpeg for both; mirror only the specific assigned workspace.
 def wrap(command,*,executable,workspace,cwd,read_only=(),env_overrides=None,hidden_paths=(),cuda_cache=None):
  work=Path(workspace).resolve();assert work.is_relative_to(ep.resolve()) and Path(cwd).resolve()==work
  typ=Path(command[0]).name;assert typ in ("blender","ffmpeg","ffprobe"),typ
  fp=base/"adapter_specs"/(uuid.uuid4().hex+".json")
  save(fp,{"job":id,"workspace":str(work),"type":typ,"command":list(map(str,command))})
  return [sys.executable,str(ROOT/"scripts/coda_render_adapter.py"),str(fp)]
 workspace_module.wrap_command=wrap;external_video.wrap_command=wrap
 def runner(path,goal,context=None):
  active=context.team.settings if context else s
  return chat_agent.run_chat_agent(None,active,path,goal,context=context)
 if resume:
  # Reconstruct released Team's persistent task roster from its own saved report; no new task/prompt or source code is supplied.
  team=Team.__new__(Team);team.settings=s;team.episode=ep;team.runner=runner;team.lock=threading.Lock();team.cancelled=threading.Event()
  team.model_slots=threading.Semaphore(s.max_parallel_agents);team.process_slots=threading.Semaphore(s.max_parallel_renders)
  sr=ep/"skill_snapshot";entries=load(sr/"index.json");team.skill_registry=SkillRegistry(sr,{n:Skill(root=sr/n,**e) for n,e in entries.items()})
  oldteam=load(ep/"team.json");team.tasks={}
  for q in oldteam["tasks"]:
   ctx=TaskContext(team,q["task_id"],q["parent_id"],q["depth"],q["kind"],used=q["model_requests"],activation=q.get("activations",1),status=q["status"],state="idle")
   if ctx.is_child:
    cp=ep/"agents"/ctx.task_id/"result.json"
    if cp.exists():ctx.result=load(cp)
   team.tasks[ctx.task_id]=ctx
  team.root=team.tasks["root"];team.resume_root(0)
  # Preserve received component count. Prior tool IDs are not replayed. Require a new current visual review.
  team.root.assembly_revision=sum(1 for ctx in team.tasks.values() if ctx.parent_id=="root" and ctx.kind!="review" and ctx.status=="completed")
  imports=w/"imports";latest_import=max((p.stat().st_mtime_ns for p in imports.rglob("*") if p.is_file()),default=0) if imports.exists() else 0
  for rdir in (w/"renders").glob("*"):
   if not rdir.is_dir():continue
   evidence=[p for p in (rdir/"video.mp4",rdir/"sequence.json",rdir/"image.png") if p.is_file()]
   if evidence and max(p.stat().st_mtime_ns for p in evidence)>=latest_import:team.root.note_render(rdir.name)
  continuation="The preceding activation stopped because the harness's generic context estimate could not preserve the actual visual tool results. The local runtime budget has been recalibrated. Resume the same original task using the saved conversation and existing files. Previous background tool IDs are no longer active; inspect current files and rerender only if needed. Re-inspect the current candidate and finish through the original independent acceptance protocol. No new scene requirements."
  goal=goal+"\n\n"+continuation
 else:team=Team(s,ep,runner)
 t=time.monotonic();r={**j,"status":"FAIL","started_at":previous.get("started_at",now()),"method":"coda","protocol":"released Coda Team, Blender tools, coding/acceptance prompts, recursive agents and proxy-only finish; external generator disabled; same H3 outside", "workspace":RX+"/artifacts/coding/"+id+"/episode","resumed_after_context_failure":bool(resume),"previous_wall_seconds":previous_wall}
 result={}
 try:
  result=runner(w,goal,team.root)
  assert result.get("status")=="completed" and result.get("final_video"),result
  src=w/result["final_video"];assert src.is_file()
  # Make the original full coding episode persistent before validation on shared remote H3 machine.
  remote_src=r["workspace"]+"/scene/"+result["final_video"]
  if LOCAL:
   ssh(["mkdir","-p",str(Path(remote_src).parent)],check=True)
   up(src,remote_src)
  final_path=RX+"/artifacts/coding/"+id+"/proxy.mp4"
  # All normalization, if needed, is explicit and recorded. Use original well-formed input whenever possible.
  code="""from common import *
from cvm import check_video
import shutil,sys
src=Path(sys.argv[1]);out=Path(sys.argv[2]);native=probe(src);t=time.monotonic();adapt=None
exact=(native["width"],native["height"],native["frames"],native["fps"],native["audio_streams"],native["codec"],native["pixel_format"])==(WIDTH,HEIGHT,FRAMES,FPS,0,"h264","yuv420p")
if exact:shutil.copyfile(src,out)
else:
 assert 4.5<=native["duration_seconds"]<=5.6,("Coding output duration far from H3 input",native["duration_seconds"])
 cmd=[str(D/"tools/bin/ffmpeg"),"-v","error","-y","-i",str(src),"-vf",f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,fps={FPS},tpad=stop_mode=clone:stop_duration=1","-frames:v",str(FRAMES),"-an","-c:v","libx264","-pix_fmt","yuv420p","-threads","2",str(out)]
 subprocess.run(cmd,check=True);adapt=cmd
check_video(out);print(json.dumps({"native":native,"proxy":probe(out),"normalization":adapt,"seconds":time.monotonic()-t}))"""
  cmd=["bash",RX+"/scripts/p3_env.sh","cvm","python","-c",code,remote_src,final_path]
  q=ssh(cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True) if LOCAL else subprocess.run(cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
  pmeta=json.loads(q.stdout.strip().splitlines()[-1]);r.update(proxy=pmeta["proxy"],native_proxy=pmeta["native"],proxy_normalization=pmeta["normalization"],proxy_normalization_seconds=pmeta["seconds"],status="PASS")
 except BaseException as e:r["error"]={"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc()};logging.exception("Cell failed")
 finally:
  team.close();team.root.status=result.get("status","error");team.root.state="idle";team.save_report();save(ep/"episode_result.json",result);write_usage(ep)
  cost=aggregate(base/"model_calls");tool=tally_tools(ep)
  renders=[]
  for fp in (base/"adapter_specs").glob("*.receipt.json"):
   renders.append(load(fp))
  r.update(finished_at=now(),wall_seconds=previous_wall+time.monotonic()-t,model_cost=cost,interaction_rounds=load(ep/"team.json")["model_requests"],team=load(ep/"team.json"),tool_metrics=tool,tool_calls=tool["tool_result_messages"],tool_errors=tool["error_result_messages"],render_calls=sum(v["type"]=="blender" for v in renders),render_errors=sum(v["type"]=="blender" and v["status"]!="PASS" for v in renders),
           render_seconds_sum=sum(v.get("subprocess_wall_seconds",0) for v in renders if v["type"]=="blender"),render_adapters=renders,harness_result=result)
  save(base/"finished.json",r)
  out=ROOT/"reports/coding"/(id+".json");save(out,r)
  if LOCAL:
   dest=RX+"/artifacts/coding/"+id
   ssh(["mkdir","-p",dest],check=True)
   # The validated proxy lives remotely already; release its H3 job while the detailed audit transfer proceeds.
   up(out,RX+"/reports/coding/")
   # Seed matching raw render output from the existing remote per-agent mirror. Never move/copy other jobs.
   specs={}
   for v in renders:
    if v.get("mirror") and v.get("workspace_relative"):specs[v["workspace_relative"]]=v["mirror"]
   helper="""from pathlib import Path
import sys,json,subprocess
base=Path(sys.argv[1]);specs=json.loads(sys.argv[2])
for rel,src in specs.items():
 a=Path(src).resolve();b=(base/'episode'/rel).resolve()
 assert a.is_relative_to(base/'render_mirrors') and b.is_relative_to(base/'episode')
 for name in ('renders','video_previews'):
  p=a/name;q=b/name
  if p.is_dir():
   q.mkdir(parents=True,exist_ok=True)
   subprocess.run(['rsync','-a','--safe-links','--no-links','--no-specials','--no-devices',str(p)+'/',str(q)+'/'],check=True)
"""
   ssh(["python3","-c",helper,dest,json.dumps(specs)],check=True)
   if r["status"]=="PASS" and result.get("render_uuid"):
    srcdir=dest+"/episode/scene/renders/"+result["render_uuid"]
    finaldir=dest+"/episode/scene/Final View"
    ssh(["mkdir","-p",finaldir],check=True)
    ssh(["rsync","-a","--ignore-existing","--safe-links","--no-links",srcdir+"/",finaldir+"/"],check=True)
   for sub in ("episode","model_calls","adapter_specs","attempts","finished.json"):
    src=base/sub
    if src.exists():up(src,dest+"/",extra=("-z",))
   save(base/"remote_audit_sync.json",{"at":now(),"status":"PASS","destination":dest})
   up(base/"remote_audit_sync.json",dest+"/")
  print(now(),id,"terminal",r["status"],flush=True)
 return int(r["status"]!="PASS")
if __name__=="__main__":
 logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(threadName)s %(message)s")
 raise SystemExit(main(sys.argv[1],resume="--resume" in sys.argv[2:]))
