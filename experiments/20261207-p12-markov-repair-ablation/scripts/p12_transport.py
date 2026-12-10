"""Finite, private localhost API transport, every physical HTTP attempt billed."""
from common import *
from coding_model import qwen_usage,content_image
import base64,copy,random,threading,urllib.request,urllib.error,concurrent.futures as cf
MODEL="qwen/qwen3.8-27b"
FIELDS=("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens","total_tokens")
class TransportError(RuntimeError):pass
class ModelError(ValueError):pass
def compact(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"),allow_nan=False)
def strict_json(s):
    def pairs(x):
        out={}
        for k,v in x:
            if k in out:raise ValueError("duplicate JSON key "+k)
            out[k]=v
        return out
    return json.loads(s.strip(),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("nonfinite "+x)))
def images(messages):return sum(sum(isinstance(part,dict) and part.get("type")=="image_url" for part in m["content"]) for m in messages if isinstance(m.get("content"),list))
def media(p):return content_image(p)
LOCK=threading.Lock();ACTIVE={}
def acquire(deadline):
    while time.monotonic()<deadline:
        if (X/"reports/STOP").exists():raise TransportError("stage stop requested")
        with LOCK:
            endpoints=[]
            for p in (X/"configs/endpoints").glob("*.json"):
                try:
                    ep=read(p)
                    if ACTIVE.get(ep["id"],0)<5:endpoints.append(ep)
                except (OSError,ValueError,KeyError):continue
            if endpoints:
                e=min(endpoints,key=lambda e:(ACTIVE.get(e["id"],0),e["id"]))
                ACTIVE[e["id"]]=ACTIVE.get(e["id"],0)+1
                return e
        time.sleep(.4)
    raise TransportError("no ready owned endpoint within deadline")
def release(ep):
    with LOCK:ACTIVE[ep["id"]]=max(0,ACTIVE.get(ep["id"],1)-1)
def redact(p):
    p=copy.deepcopy(p)
    for m in p["messages"]:
        if isinstance(m["content"],list):
            for part in m["content"]:
                if part["type"]=="image_url":
                    u=part["image_url"]["url"]
                    # deepcopy preserves aliasing when the same fixed-state image
                    # object appears in multiple history turns. Redact once.
                    if isinstance(u,str):
                        part["image_url"]["url"]={"data_uri_sha256":hashlib.sha256(u.encode()).hexdigest(),"encoded_chars":len(u)}
                    else:
                        assert isinstance(u,dict) and "data_uri_sha256" in u
    return p
def payload(messages,schema,nonthinking=False,seed=42,temperature=.5,max_tokens=None):
    p={"model":MODEL,"stream":False,"messages":messages,"seed":seed,"return_token_ids":True,
       "temperature":temperature,"top_p":.95,"top_k":20,"min_p":0.0,"presence_penalty":0.0,"repetition_penalty":1.0,"max_tokens":max_tokens or (2048 if nonthinking else 16000)}
    if nonthinking:p.update(temperature=0.,chat_template_kwargs={"enable_thinking":False})
    else:p["reasoning_effort"]="low"
    if schema is not None:p["structured_outputs"]={"json":schema,"disable_any_whitespace":True}
    return p
def request(messages,folder,*,schema,nonthinking=False,seed=42,temperature=.5,max_tokens=None):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);p=payload(messages,schema,nonthinking,seed,temperature,max_tokens);digest=canonical(p)
    final=folder/"result.json";ni=images(messages)
    if final.exists():
        z=read(final);assert z["request_sha256"]==digest,(folder,"request drift")
        if z["status"]=="PASS":return (folder/"content.txt").read_text()
        if z["status"]=="MODEL_FAILURE":raise ModelError(z["error"])
    # A successfully returned model completion (including truncation) never gets resampled.
    for attempt in range(1+len(list(folder.glob("attempt_*"))),1+len(list(folder.glob("attempt_*")))+5):
        ep=acquire(time.monotonic()+1800)
        d=folder/f"attempt_{attempt:02d}";d.mkdir(exist_ok=False)
        write(d/"request.json",redact(p))
        r={"status":"PENDING","request_sha256":digest,"at":now(),"endpoint_id":ep["id"],"physical_gpu":ep["gpu"],"images_in_request":ni,"effort":p.get("reasoning_effort","nonthinking"),"usage":{}}
        write(d/"model_receipt.json",r);start=time.monotonic();terminal=False;txt=""
        try:
            req=urllib.request.Request(ep["base"]+"/chat/completions",data=compact(p).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+ep["key"]},method="POST")
            try:
                with urllib.request.urlopen(req,timeout=1200) as f:
                    status=f.status;body=json.loads(f.read())
            except urllib.error.HTTPError as e:
                status=e.code;raw=e.read().decode(errors="replace")
                try:body=json.loads(raw)
                except ValueError:body={"raw":raw[:3000]}
            r["http_status"]=status;write(d/"response.json",{"http_status":status,"body":body})
            if status==200:
                terminal=True
                u=qwen_usage(body);provider=body.get("usage") or {}
                if type(u.get("input_tokens")) is int and type(u.get("output_tokens")) is int:
                    actual=provider.get("total_tokens")
                    u["total_tokens"]=actual if type(actual) is int else u["input_tokens"]+u["output_tokens"]
                    u["sum_consistent"]=u["total_tokens"]==u["input_tokens"]+u["output_tokens"]
                c=body["choices"][0];r["finish_reason"]=c.get("finish_reason")
                if nonthinking and u["reasoning_tokens"] is None and not c.get("message",{}).get("reasoning_content"):
                    u["reasoning_tokens"]=0;u["reasoning_count_basis"]="explicit nonthinking template, no reasoning content"
                r["usage"]=u;txt=c.get("message",{}).get("content") or ""
                if txt:(d/"content.txt").write_text(txt)
                if r["finish_reason"]!="stop" or not txt:raise ModelError("model finish="+str(r["finish_reason"])+" empty="+str(not txt))
                r["status"]="PASS"
            elif status in (400,401,403,404,413,422):
                terminal=True;raise ModelError("HTTP "+str(status)+": "+str(body)[:700])
            else:raise TransportError("HTTP "+str(status)+": "+str(body)[:300])
        except Exception as e:r.update(status="FAIL",error=f"{type(e).__name__}: {str(e)[:650]}")
        finally:
            r.update(wall_seconds=time.monotonic()-start,finished_at=now());write(d/"model_receipt.json",r);release(ep)
        if r["status"]=="PASS":
            (folder/"content.txt").write_text(txt);write(final,{"status":"PASS","request_sha256":digest,"receipt":str(d/"model_receipt.json")});return txt
        if terminal:
            write(final,{"status":"MODEL_FAILURE","request_sha256":digest,"error":r.get("error"),"receipt":str(d/"model_receipt.json")})
            raise ModelError(r.get("error","model failure"))
        time.sleep(min(12,2*attempt))
    raise TransportError("five bounded transport attempts failed; all attempts recorded")
def accounting(folder):
    rows=[read(p) for p in sorted(Path(folder).rglob("model_receipt.json"))] if Path(folder).exists() else []
    cov={k:sum(type(r.get("usage",{}).get(k)) is int for r in rows) for k in FIELDS}
    sums={k:sum(r["usage"][k] for r in rows if type(r.get("usage",{}).get(k)) is int) for k in FIELDS}
    good=sum(r["status"]=="PASS" for r in rows)
    return {**sums,"coverage":cov,"calls":len(rows),"successful_calls":good,"images_sent_total":sum(r["images_in_request"] for r in rows),"model_seconds_sum":sum(r.get("wall_seconds",0) for r in rows),"complete_usage":all(cov[k]==len(rows) for k in ("input_tokens","output_tokens","total_tokens")),"unknown_core_usage_calls":len(rows)-min(cov[k] for k in ("input_tokens","output_tokens","total_tokens"))}
