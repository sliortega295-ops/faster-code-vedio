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
