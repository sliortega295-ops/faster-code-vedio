"""Finite model-turn transport for P3 coding. No model endpoint for the closed role."""
import os,sys,json,time,datetime,hashlib,base64,subprocess,uuid,threading
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REMOTE="experiments/20261130-p3-baselines-e0"
LOCAL=not str(ROOT).startswith("/path/to/EXTERNAL_DATA/")
MODEL_CLOSED="gpt-6.2-astra";MODEL_QWEN="qwen/qwen3.8-27b"
FIELDS=("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def h(b):return hashlib.sha256(b).hexdigest()
def save(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_name(p.name+"."+uuid.uuid4().hex+".tmp");t.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n");t.replace(p)
def load(p):return json.loads(Path(p).read_text())
def content_image(p):
 p=Path(p);return {"type":"image_url","image_url":{"url":"data:image/"+("jpeg" if p.suffix.lower() in (".jpg",".jpeg") else "png")+";base64,"+base64.b64encode(p.read_bytes()).decode()}}
def qwen_usage(b):
 u=b.get("usage") or {};pd=u.get("prompt_tokens_details") or {};cd=u.get("completion_tokens_details") or {};ch=(b.get("choices") or [{}])[0];tokens=ch.get("token_ids")
 inp=u.get("prompt_tokens");cached=pd.get("cached_tokens");out=u.get("completion_tokens");reason=cd.get("reasoning_tokens");basis="provider"
 if reason is None and isinstance(tokens,list):
  start,end=248068,248069
  if end in tokens:
   stop=tokens.index(end);first=tokens.index(start)+1 if start in tokens[:stop] else 0
   reason=stop-first;basis="exact generated token_ids before Qwen </think>, excluding delimiters"
  elif ch.get("message",{}).get("reasoning_content") and not ch.get("message",{}).get("content"):
   reason=len(tokens)-int(bool(tokens) and tokens[0]==start);basis="all raw generated token IDs reason-only; excluding opening delimiter"
  elif not ch.get("message",{}).get("reasoning_content") and ch.get("message",{}).get("content"):
   # In the xhigh thinking template, absence of a closing boundary is not enough to establish an exact count.
   reason=None;basis="not exposed / marker absent"
 return {"input_tokens":inp,"cached_input_tokens":cached,"output_tokens":out,"reasoning_tokens":reason,"reasoning_count_basis":basis,"raw_output_tokens":len(tokens) if isinstance(tokens,list) else None}
def flatten(messages,workspace):
 lines=[];images=[];evidence=[]
 for i,m in enumerate(messages):
  lines.append(f"\n--- {m.get('role','user').upper()} MESSAGE {i} ---")
  c=m.get("content") or ""
  if isinstance(c,str):lines.append(c);continue
  for part in c:
   if part.get("type") in ("text","input_text"):lines.append(part["text"])
   elif part.get("type")=="image_url":
    u=part["image_url"];u=u.get("url") if isinstance(u,dict) else u
    assert u.startswith("data:image/"),"Only local evidence allowed"
    head,enc=u.split(",",1);kind=head.split("/")[1].split(";")[0];assert kind in ("png","jpeg","jpg","webp")
    raw=base64.b64decode(enc,validate=True);assert len(raw)<=20*1024*1024
    name=f"image_{len(images)+1:03d}."+("jpg" if kind=="jpeg" else kind)
    (workspace/name).write_bytes(raw);images.append(name);evidence.append({"label":name,"sha256":h(raw),"bytes":len(raw)})
    lines.append(f"<ATTACHMENT {len(images)}: {name}; visual evidence at this point in transcript>")
   else:raise ValueError("Unsupported evidence part")
 pre=("You are the next coding-model turn in a fresh isolated evaluation harness. "
      "The following transcript is your only task context. Its tool protocol is executed by the outer harness. "
      "Use only the supplied evidence and authorized workspace/render tools. No native tools, network search, other jobs or directories. "
      "Return only the next assistant response in the requested format (JSON where the harness requires JSON).\n")
 return pre+"\n".join(lines),images,evidence
def closed_call(messages,folder):
 assert LOCAL, "Closed role can only be invoked directly on the local workstation"
 folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
 # A new empty runtime per turn: no parent session, memory, or project mount.
 run=ROOT/"local_codex_runtime"/uuid.uuid4().hex;run.mkdir(parents=True,mode=0o700)
 work=run/"work";work.mkdir();home=run/"home";home.mkdir(mode=0o700)
 prompt,images,evidence=flatten(messages,work)
 binary=Path("/path/to/LOCAL_HOME/.nvm/versions/node/v20.20.0/lib/node_modules/@openai/codex/node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex")
 auth=Path("/path/to/LOCAL_HOME/.codex/auth.json")
 cmd=["bwrap","--die-with-parent","--unshare-pid","--unshare-ipc","--unshare-uts","--clearenv",
      "--ro-bind","/usr","/usr","--ro-bind","/lib","/lib","--ro-bind","/lib64","/lib64","--symlink","usr/bin","/bin","--proc","/proc","--dev","/dev","--tmpfs","/tmp",
      "--dir","/etc","--ro-bind","/etc/resolv.conf","/etc/resolv.conf","--ro-bind","/etc/hosts","/etc/hosts","--ro-bind","/etc/ssl","/etc/ssl",
      "--ro-bind",str(binary),"/codex","--bind",str(home),"/codex-runtime","--ro-bind",str(auth),"/codex-runtime/auth.json",
      "--ro-bind",str(work),"/work","--dir","/isolated-home","--setenv","HOME","/isolated-home","--setenv","CODEX_HOME","/codex-runtime","--setenv","PATH","/usr/bin:/bin","--setenv","LANG","C.UTF-8",
      "--setenv","HTTP_PROXY","http://127.0.0.1:7897","--setenv","HTTPS_PROXY","http://127.0.0.1:7897","--chdir","/work","/codex","exec","--ignore-user-config","--ignore-rules",
      "--disable","memories","--disable","shell_tool","--disable","multi_agent","--disable","skill_search","--disable","tool_suggest","--disable","code_mode_host","--skip-git-repo-check","--json","-s","read-only","-m",MODEL_CLOSED,
      "-c",'web_search="disabled"',"-c","mcp_servers={}","-c",'model_reasoning_effort="xhigh"']
 for img in images:cmd+=["-i","/work/"+img]
 cmd+=["-"]
 rec={"model":MODEL_CLOSED,"started_at":now(),"transcript_sha256":h(prompt.encode()),"image_evidence":evidence,"isolation":{"fresh_session":True,"host_project_mounts":0,"native_shell_web_agent_tools_disabled":True,"api_transport_only":True,"effort":"xhigh"},"status":"FAIL"}
 t=time.monotonic();events=[];p=None
 try:
  # Log just raw event stream and stderr (not auth/session state).
  with (folder/"events.jsonl").open("w") as out,(folder/"stderr.log").open("w") as e:
   p=subprocess.run(cmd,input=prompt,text=True,stdout=out,stderr=e,timeout=1800)
  rec["returncode"]=p.returncode
  for line in (folder/"events.jsonl").open():
   try:events.append(json.loads(line))
   except ValueError:pass
  done=[v for v in events if v.get("type")=="turn.completed"]
  msgs=[v["item"]["text"] for v in events if v.get("type")=="item.completed" and v.get("item",{}).get("type")=="agent_message" and v["item"].get("text")]
  native=[v for v in events if v.get("type") in ("item.started","item.completed","item.updated") and v.get("item",{}).get("type") in ("command_execution","file_change","mcp_tool_call","web_search","collab_tool_call","browser_use","dynamic_tool_call")]
  rec["unexpected_native_tools"]=len(native);rec["events_sha256"]=h((folder/"events.jsonl").read_bytes())
  if done:
   u=done[-1]["usage"];rec["usage"]={k:u.get(k) for k in ("input_tokens","cached_input_tokens","output_tokens")};rec["usage"]["reasoning_tokens"]=u.get("reasoning_output_tokens");rec["usage"]["reasoning_count_basis"]="codex turn.completed.usage.reasoning_output_tokens"
  assert p.returncode==0 and done and msgs and not native,"Isolated Codex turn did not complete"
  assert all(type(rec["usage"].get(k))==int and rec["usage"][k]>=0 for k in FIELDS)
  text=msgs[-1];rec["status"]="PASS";rec["content_sha256"]=h(text.encode())
  return text,rec
 except BaseException as exc:
  rec["error"]=f"{type(exc).__name__}: {exc}"
  raise
 finally:
  rec["wall_seconds"]=time.monotonic()-t;rec["finished_at"]=now();save(folder/"model_receipt.json",rec)
  # No authentication or Codex runtime state is part of any remote transfer.
def call(messages,backbone,folder,max_tokens=20000,system_protocol=True):
 folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
 if backbone=="closed":return closed_call(messages,folder)
 assert not LOCAL
 from qwen_api import api
 payload={"model":MODEL_QWEN,"stream":False,"messages":messages,"temperature":0.2,"seed":42,"max_tokens":max_tokens,"reasoning_effort":"xhigh","return_token_ids":True}
 t=time.monotonic();r={"model":MODEL_QWEN,"status":"FAIL","started_at":now(),"request_sha256":h(json.dumps(payload,ensure_ascii=False,sort_keys=True).encode())}
 try:
  resp=api(payload,timeout=1800);save(folder/"response.json",resp)
  if resp["http_status"]!=200:raise RuntimeError(f"HTTP {resp['http_status']}: "+str(resp["body"])[:900])
  b=resp["body"];choice=b["choices"][0];r["usage"]=qwen_usage(b);r["finish_reason"]=choice.get("finish_reason")
  text=choice["message"].get("content") or ""
  if not text or choice["finish_reason"]!="stop":raise ValueError("Model returned no complete tool response: "+str(choice.get("finish_reason")))
  r["status"]="PASS";return text,r
 except BaseException as exc:r["error"]=f"{type(exc).__name__}: {exc}";raise
 finally:r["wall_seconds"]=time.monotonic()-t;r["finished_at"]=now();save(folder/"model_receipt.json",r)
def aggregate(folder):
 rows=[]
 for f in sorted(Path(folder).rglob("model_receipt.json")):
  q=load(f);rows.append(q)
 totals={}
 for k in FIELDS:
  vals=[q.get("usage",{}).get(k) for q in rows if q.get("usage")]
  totals[k]=sum(vals) if vals and all(type(v)==int for v in vals) else None
  totals[k+"_known_sum"]=sum(v for v in vals if type(v)==int)
  totals[k+"_known_turns"]=sum(type(v)==int for v in vals)
 return {"attempted_model_calls":len(rows),"successful_model_calls":sum(q.get("status")=="PASS" for q in rows),"usage_reported_calls":sum(bool(q.get("usage")) for q in rows),"model_error_calls":sum(q.get("status")!="PASS" for q in rows),"model_seconds_sum":sum(q.get("wall_seconds",0) for q in rows),"tokens":totals,"reasoning_count_bases":sorted({q["usage"].get("reasoning_count_basis","unknown") for q in rows if q.get("usage")})}
