from common import *
import urllib.request,urllib.error,base64
def endpoint():
 return read(Path(os.environ["P14_QWEN_ENDPOINT"])) if os.environ.get("P14_QWEN_ENDPOINT") else read(X/"configs/qwen_endpoint.json")
def api(payload,timeout=2300):
 ep=endpoint();url=ep["base_url"]+"/chat/completions"
 req=urllib.request.Request(url,data=json.dumps(payload,ensure_ascii=False).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+ep["api_key"]})
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 try:
  with opener.open(req,timeout=timeout) as r:return {"http_status":r.status,"body":json.loads(r.read())}
 except urllib.error.HTTPError as e:
  b=e.read()
  try:b=json.loads(b)
  except ValueError:b=b.decode(errors="replace")
  return {"http_status":e.code,"body":b}
def media_part(path,kind="image"):
 path=Path(path);mime="video/mp4" if kind=="video" else "image/png" if path.suffix==".png" else "image/jpeg"
 return {"type":kind+"_url",kind+"_url":{"url":f"data:{mime};base64,"+base64.b64encode(path.read_bytes()).decode()}}
def payload(user,*,system="You are a strict visual evaluator. Return the requested structured answer, using only visible evidence.",temperature=0,max_tokens=4096,**kw):
 return {"model":"qwen/qwen3.8-27b","stream":False,"temperature":temperature,"seed":42,"max_tokens":max_tokens,"messages":[{"role":"system","content":system},{"role":"user","content":user}],**kw}
def usage(b):
 u=b.get("usage") or {};pd=u.get("prompt_tokens_details") or {};cd=u.get("completion_tokens_details") or {}
 return {"input_tokens":u.get("prompt_tokens",u.get("input_tokens")),"cached_input_tokens":pd.get("cached_tokens",u.get("cached_input_tokens")),"output_tokens":u.get("completion_tokens",u.get("output_tokens")),"reasoning_tokens":cd.get("reasoning_tokens",u.get("reasoning_tokens"))}
def response_json(resp):
 if resp["http_status"]!=200:raise RuntimeError(f"HTTP {resp['http_status']}: {str(resp['body'])[:1800]}")
 b=resp["body"];choice,=b["choices"]
 if choice["finish_reason"]!="stop":raise ValueError("finish_reason="+str(choice["finish_reason"]))
 s=choice["message"].get("content")
 if not isinstance(s,str):raise ValueError("Missing content")
 s=s.rsplit("</think>",1)[-1].strip()
 if s.startswith(chr(96)*3):
  s=s[s.find("\n")+1:];s=s[:-3].strip() if s.endswith(chr(96)*3) else s
 return json.loads(s)
