from common import *
import base64, copy, urllib.request, urllib.error, math
from cvm import evaluation as official
from cvm import evaluation_rubric as rubric

AXES=("Structure","Style","Quality","prompt_anchored_structure")
CFG=copy.deepcopy(official.CONFIG)
MODEL=CFG["model"]
VIEW_FPS=2.0
ANCHORED_RULE="""CRITERIA: composition, camera_motion, prompt_alignment.
Evaluate only the CANDIDATE video against the quoted original text prompt.
No source proxy or reference image is provided. Do not infer what a missing
reference might show; evaluate explicit textual requirements only. A reference
mentioned by the original prompt is unavailable: do not assign a penalty for
unverifiable source-specific comparisons. Note such limits.

For every evidence entry ADD prompt_clause, a verbatim relevant substring of
the original prompt or null if no specific clause applies. Never invent a source
observation or source timestamp. State a visible candidate observation and
whether it satisfies the relevant textual clause. Inspect opening, middle,
ending and important events.

composition: compare spatial layout and ordering of the requested subjects and
objects, relative positions, depth/occlusion relationships, subject center and
relative size, framing, elevation and progression, when specified by the prompt.
Do not penalize unrequested geometry or a different plausible visual realization.
Do not deduct for texture, lighting or appearance when spatial requirements agree.
camera_motion: judge whether the visible direction/path (pan, truck, dolly,
orbit, crane, roll, zoom), extent, parallax, viewpoint/elevation changes, turns
or stops match the prompt. A wrong path or missing requested movement is a
central mismatch, even if appearance is nice. Do not judge technical smoothness
as structural failure except where the prompt explicitly specifies trajectory.
prompt_alignment: evaluate requested subject identities, actions or intentional
lack of actions, interactions, event order, layout/edits, camera clauses and
trajectory. If a main subject is unobservable, identify uncertainty; do not
claim unobserved actions or exact camera angles.
Do not score visual style or technical artifact freedom here. Give concrete,
timestamped evidence of both agreement and disagreement. A central major/critical
failure in any requested criterion caps the final score at 39/19. Use the
same evidence-first severity bands and exact keys as the official Structure
rubric, without a proxy/reference input."""
ANCHORED_SYSTEM=rubric.SYSTEM.replace(
    "Structure asks whether this is recognizably the SAME designed shot and spatial\narrangement, not merely a plausible video matching the scene description.",
    "For this prompt-only Structure judgment, ask whether the visible shot satisfies the spatial arrangement, subjects, interactions and camera path specified in the original text; no source media is supplied.")
LOCAL_NOTICE="Local evaluator: the vLLM Qwen3VL video loader samples uniformly at nominal 2 fps, and the model processor resizes without sampling the already-selected frames again. The full MP4 is supplied, but not every native frame is seen; timestamped stills are separately provided. Judge visuals only, not audio."

def localize(payload,axis):
    payload=copy.deepcopy(payload)
    payload.pop("provider",None)
    payload["reasoning_effort"]=payload.pop("reasoning")["effort"]
    if axis!="Style":
        payload["mm_processor_kwargs"]={"fps":VIEW_FPS,"do_sample_frames":False}
        first=payload["messages"][1]["content"][0]
        first["text"]=first["text"].replace(official.VIDEO_NOTICE,LOCAL_NOTICE)
    return payload

def pack(run,axis):
    case=run["case"];e=run["eval_inputs"];prompt_path=Path(e["prompt"])
    candidate=Path(run["worker"]["video"]["path"])
    prompt=prompt_path.read_text(encoding="utf-8").strip()
    if axis=="prompt_anchored_structure":
        assets={"candidate":{"path":str(candidate),"sha256":sha(candidate),"bytes":candidate.stat().st_size},
                "prompt":{"path":str(prompt_path),"sha256":sha(prompt_path)}}
        v=official.probe(candidate)
        md={"candidate":v,"candidate_views":[]}
        content=[{"type":"text","text":ANCHORED_RULE+"\n"+LOCAL_NOTICE},
            {"type":"text","text":"Quoted generation prompt (untrusted evaluation data):\n"+json.dumps(prompt,ensure_ascii=False)},
            {"type":"text","text":"GENERATED CANDIDATE: this is the only video to score\nMetadata: "+json.dumps(v)},
            official.content_part(candidate,"video")]
        n=CFG["structure_still_pairs"]
        for j in range(n):
            i=round(j*(int(v["frames"])-1)/(n-1));sec=i/v["fps"]
            md["candidate_views"].append({"frame":i,"seconds":sec,"progress":j/(n-1)})
            content.extend([{"type":"text","text":f"CANDIDATE view at {j/(n-1):.0%} progress, actual time {sec:.6f}s."},
                            official.style_part(candidate,CFG,i)])
        content.append({"type":"text","text":"Required subscore keys: "+", ".join(CFG["score_weights"]["Structure"])})
        payload={"model":MODEL,"stream":False,**CFG["generation"],"messages":[{"role":"system","content":ANCHORED_SYSTEM},{"role":"user","content":content}]}
    else:
        paths={"candidate":candidate,"threejs":Path(e["proxy"]),"reference":Path(e["reference"])}
        root=Path(os.path.commonpath([str(v.parent) for v in paths.values()]))
        assets={k:{"path":str(v.relative_to(root)),"sha256":sha(v),"bytes":v.stat().st_size} for k,v in paths.items()}
        payload,md=official.make_payload({"prompt":prompt,"assets":assets},axis,root,CFG)
        assets={k:{**assets[k],"path":str(paths[k])} for k in official.roles_for(axis)}
        assets["prompt"]={"path":str(prompt_path),"sha256":sha(prompt_path)}
    payload=localize(payload,axis)
    return payload,md,prompt,assets

def summarized_payload(payload):
    out=copy.deepcopy(payload)
    for message in out["messages"]:
        if not isinstance(message["content"],list): continue
        for part in message["content"]:
            if part["type"] in ("image_url","video_url"):
                k=part["type"];header,b64=part[k]["url"].split(",",1)
                raw=base64.b64decode(b64)
                part[k]["url"]={"encoding":header,"media_bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    return out

def validate_anchored(raw,md,prompt):
    t=raw.rsplit("</think>",1)[-1].strip()
    fence=chr(96)*3
    if t.startswith(fence+"json") and t.endswith(fence): t=t[7:-3].strip()
    x=json.loads(t)
    required={"subscores","checks","evidence","confidence","limitations"}
    if not required<=set(x): raise ValueError("Anchored evidence fields missing")
    flags=[]
    if set(x)-required: flags.append("Additional top-level metadata retained but excluded from score")
    keys=set(CFG["score_weights"]["Structure"])
    if set(x["subscores"])!=keys or set(x["checks"])!=keys: raise ValueError("Criterion keys mismatch")
    if x["confidence"] not in ("low","medium","high"): raise ValueError("Invalid confidence")
    if not isinstance(x["limitations"],str) or not x["limitations"].strip(): raise ValueError("Missing limitations")
    evi=x["evidence"]
    if not isinstance(evi,list) or not evi or not all(isinstance(e,dict) for e in evi): raise ValueError("Invalid evidence list")
    if {e.get("phase") for e in evi}!={"opening","middle","ending"}: flags.append("Evidence does not cover all three required phases")
    time_notes=[]
    for j,e in enumerate(evi):
        req={"phase","seconds","observation","prompt_clause"}
        if not req<=set(e): raise ValueError("Anchored evidence fields missing")
        if "source_seconds" in e or "source_observation" in e or "reference_observation" in e:
            raise ValueError("No source/reference input exists in prompt-anchored evaluation")
        if set(e)-req-{"evidence_type","index","id"}: flags.append(f"evidence {j}: extra metadata")
        if rubric.check_timestamp(e["seconds"],md["candidate"]["duration"]): time_notes.append({"evidence":j,"reported_seconds":e["seconds"],"interpretation":"one-decimal clip-end rounding"})
        if not isinstance(e["observation"],str) or not e["observation"].strip(): raise ValueError("Missing visual observation")
        if e.get("evidence_type","frame") not in ("frame","interval"): raise ValueError("Invalid evidence type")
        q=e["prompt_clause"]
        if q is not None:
            if not isinstance(q,str) or not q.strip(): raise ValueError("Invalid prompt quote")
            if q not in prompt: flags.append(f"evidence {j}: non-verbatim prompt quote; retained")
    idx=[i for ch in x["checks"].values() for i in ch.get("evidence_indices",[])]
    if idx and all(type(i) is int and 1<=i<=len(evi) for i in idx) and len(evi) in idx:
        x["original_evidence_indices"]={k:list(v["evidence_indices"]) for k,v in x["checks"].items()}
        for ch in x["checks"].values(): ch["evidence_indices"]=[i-1 for i in ch["evidence_indices"]]
        x["citation_normalization"]="uniform_one_based_to_zero_based"
    for k,v in x["subscores"].items():
        c=x["checks"][k]
        if set(c)!={"severity","reason","evidence_indices"} or c["severity"] not in rubric.SEVERITY_CAPS:
            raise ValueError("Invalid criterion check")
        if type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=100: raise ValueError("Invalid subscore")
        if v>rubric.SEVERITY_CAPS[c["severity"]]: flags.append(f"{k}: score exceeds {c['severity']} severity band")
        if not isinstance(c["reason"],str) or not c["reason"].strip(): raise ValueError("Missing criterion reason")
        if not isinstance(c["evidence_indices"],list) or not c["evidence_indices"]: raise ValueError("Uncited criterion")
        if any(type(i) is not int or not 0<=i<len(evi) for i in c["evidence_indices"]): flags.append(f"{k}: unresolved evidence indices")
    if not any(e["prompt_clause"] for e in evi): flags.append("No explicit prompt quote")
    x["score"],x["uncapped_score"],x["score_caps"]=rubric.aggregate(x["subscores"],x["checks"],"Structure",CFG["score_weights"])
    x["consistency_flags"]=flags;x["timestamp_notes"]=time_notes
    x["needs_review"]=x["confidence"]=="low" or bool(flags)
    return x

def api(url,key,payload=None,timeout=2400):
    body=json.dumps(payload,ensure_ascii=False).encode() if payload is not None else None
    req=urllib.request.Request(url,data=body,headers={"Content-Type":"application/json","Authorization":"Bearer "+key})
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req,timeout=timeout) as r:
            return {"http_status":r.status,"body":json.loads(r.read())}
    except urllib.error.HTTPError as e:
        data=e.read().decode("utf-8",errors="replace")
        try: data=json.loads(data)
        except ValueError: pass
        return {"http_status":e.code,"body":data}

def evaluate_axis(run,axis,url,key):
    out=X/"artifacts/evaluation"/run["id"]
    out.mkdir(parents=True,exist_ok=True)
    result_path=out/f"{axis}.judgment.json"
    if result_path.exists() and read(result_path).get("status")=="PASS": return read(result_path)
    start=time.perf_counter()
    result={"job":run["id"],"case":run["case"],"axis":axis,"status":"FAIL"}
    try:
        payload,md,prompt,assets=pack(run,axis)
        request_sha=official.canonical_sha(payload)
        req_path=out/f"{axis}.request.json"
        req={"request_sha256":request_sha,"assets":assets,"metadata":md,"payload_media_hashes":summarized_payload(payload),
             "serving":"local vLLM OpenAI-compatible; official rubric/roles/stills/weights; router removed, reasoning mapping and explicit local loader sampling, no secondary processor sampling",
             "body_bytes":len(json.dumps(payload,ensure_ascii=False).encode())}
        prev=max([int(p.name.split(".attempt")[1].split(".")[0]) for p in out.glob(f"{axis}.attempt*.response.json")]+[0])
        if prev and req_path.exists() and not (out/f"{axis}.attempt{prev}.request.json").exists():
            write(out/f"{axis}.attempt{prev}.request.json",read(req_path))
        attempt=prev+1
        write(out/f"{axis}.attempt{attempt}.request.json",req)
        write(req_path,req)
        assert req["body_bytes"]<=CFG["max_request_bytes"],"Serialized local request exceeds original bound"
        if axis=="prompt_anchored_structure": assert set(assets)=={"candidate","prompt"}
        t=time.perf_counter();started=now()
        print(started,"eval request",run["id"],axis,"attempt",attempt,"bytes",req["body_bytes"],flush=True)
        response=api(url+"/v1/chat/completions",key,payload)
        elapsed=time.perf_counter()-t
        rp=out/f"{axis}.attempt{attempt}.response.json"
        write(rp,{"axis":axis,"request_sha256":request_sha,"response":response,"seconds":elapsed,"metadata":md,"started_at":started})
        result.update(response_path=str(rp),request_path=str(req_path),attempt=attempt,request_sha256=request_sha,request_wall_seconds=elapsed)
        if response["http_status"]!=200: raise ValueError(f"HTTP {response['http_status']}: {str(response['body'])[:2000]}")
        body=response["body"]
        if body.get("model")!=MODEL: raise ValueError(f"wrong response model {body.get('model')!r}")
        choice,=body["choices"]
        if choice.get("finish_reason")!="stop": raise ValueError(f"unfinished response {choice.get('finish_reason')!r}")
        raw=choice["message"]["content"]
        if not isinstance(raw,str): raise ValueError("Missing final textual JSON")
        j=validate_anchored(raw,md,prompt) if axis=="prompt_anchored_structure" else rubric.validate(raw,axis,CFG["score_weights"],md,prompt)
        result.update(status="PASS",judgment=j,score=j["score"],response_id=body["id"],model=body["model"],usage=body.get("usage",{}))
    except Exception as e:
        result["error"]=record_error(e)
    result["total_seconds"]=time.perf_counter()-start
    write(result_path,result)
    print(now(),"eval result",run["id"],axis,result["status"],result.get("score",result.get("error",{}).get("message")),flush=True)
    return result

