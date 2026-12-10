"""Pinned public snapshots, direct to remote persistent project storage."""
from common import *
from huggingface_hub import HfApi,snapshot_download
import concurrent.futures as cf,math,struct,collections
ENDPOINT="https://hf-mirror.com"
REPOS={
 "fun":("alibaba-pai/Wan2.1-Fun-1.3B-Control","ce96ebd52b1134d2c8a903ceb491ab27aa1e5b7c","Wan2.1-Fun-1.3B-Control"),
 "vace":("Wan-AI/Wan2.1-VACE-1.3B-diffusers","ec4d2cb062b548996b179d493fdd05340de702a1","Wan2.1-VACE-1.3B-diffusers"),
}
def count_safetensors(files):
    counts=collections.Counter();per=[]
    for p in files:
        with p.open("rb") as f:
            n=struct.unpack("<Q",f.read(8))[0];assert 0<n<16*1024*1024
            header=json.loads(f.read(n))
        c=collections.Counter()
        for k,v in header.items():
            if k!="__metadata__":c[v["dtype"]]+=math.prod(v["shape"])
        counts.update(c);per.append({"path":str(p),"bytes":p.stat().st_size,"tensor_elements":sum(c.values()),"dtypes":dict(c)})
    return {"tensor_elements":sum(counts.values()),"dtypes":dict(counts),"files":per,"scope":"stored diffusion transformer tensor elements; excludes text encoder and VAE"}
def record_shared():
    p=Path("/path/to/EXTERNAL_DATA/models/Wan2.1-T2V-1.3B-Diffusers")
    assert p.is_dir() and (p/"model_index.json").exists()
    files=sorted((p/"transformer").glob("*.safetensors"))
    assert files and (p/"text_encoder/config.json").is_file() and (p/"vae/config.json").is_file()
    for sub in ("text_encoder","transformer"):
        for idx in (p/sub).glob("*.safetensors.index.json"):
            assert all((idx.parent/v).is_file() for v in set(read(idx)["weight_map"].values()))
    z={"status":"PASS","at":now(),"model_path":str(p),"read_only_shared":True,"parameters":count_safetensors(files),"config_hashes":{str(f.relative_to(p)):sha(f) for f in p.rglob("*.json")}}
    write(X/"reports/assets_sdedit.json",z);return z
def worker(name):
    repo,rev,folder=REPOS[name];dest=D/"models"/folder
    out=X/"reports"/("assets_"+name+".json");start=time.perf_counter()
    z={"status":"DOWNLOADING","at":now(),"repo":repo,"revision":rev,"endpoint":ENDPOINT,"model_path":str(dest)}
    write(out,z)
    try:
        meta=HfApi(endpoint=ENDPOINT).model_info(repo,revision=rev,files_metadata=True,timeout=30)
        assert meta.sha==rev
        # Ignore illustrative assets; all config/tokenizer/weights are retained.
        selected=[f for f in meta.siblings if not f.rfilename.startswith("assets/")]
        dest.mkdir(parents=True,exist_ok=True)
        reused=[]
        # Reuse only byte-identical, pre-existing read-only files with exact public digest.
        candidates={f.rfilename:Path("/path/to/EXTERNAL_DATA/models/Wan2.2-T2V-A14B-Diffusers")/f.rfilename for f in selected if name=="vace" and f.rfilename.startswith("text_encoder/") and f.lfs}
        if name=="fun":candidates["models_t5_umt5-xxl-enc-bf16.pth"]=Path("/path/to/EXTERNAL_DATA/models/Wan2.2-TI2V-5B-Diffusers/models_t5_umt5-xxl-enc-bf16.pth")
        if name=="vace":candidates["vae/diffusion_pytorch_model.safetensors"]=Path("/path/to/EXTERNAL_DATA/models/Wan2.1-T2V-1.3B-Diffusers/vae/diffusion_pytorch_model.safetensors")
        hashlog=X/"logs/reuse_candidate_hashes.txt"
        known={line.split(maxsplit=1)[1].strip():line.split()[0] for line in hashlog.read_text().splitlines() if len(line.split(maxsplit=1))==2} if hashlog.exists() else {}
        for f in selected:
            q=candidates.get(f.rfilename);target=dest/f.rfilename
            if q is not None and q.is_file() and f.lfs and q.stat().st_size==f.size and (known.get(str(q)) or sha(q))==f.lfs.sha256:
                if target.exists():
                    if sha(target)!=f.lfs.sha256:raise ValueError("Existing conflicting complete file: "+str(target))
                else:
                    target.parent.mkdir(parents=True,exist_ok=True);target.symlink_to(q)
                reused.append({"path":f.rfilename,"read_only_source":str(q),"verified_sha256":f.lfs.sha256,"bytes":f.size})
        z["reused_read_only"]=reused;write(out,z)
        selected_download=[f.rfilename for f in selected if f.rfilename not in {r["path"] for r in reused}]
        large=[f for f in selected if f.rfilename in selected_download and f.lfs and f.size>1000*1024**2]
        if large:
            from range_mirror import fetch
            def one(f):
                try:return fetch(name,f,dest)
                except Exception as e:
                    print("range mirror failed; using HF for",f.rfilename,str(e),flush=True);return {"path":f.rfilename,"error":str(e),"source":"HF fallback"}
            with cf.ThreadPoolExecutor(max_workers=2) as ex:z["range_downloads"]=list(ex.map(one,large))
            write(out,z)
            verified={r["path"] for r in z["range_downloads"] if "error" not in r}
            selected_download=[f for f in selected_download if f not in verified]
        if selected_download:snapshot_download(repo_id=repo,revision=rev,endpoint=ENDPOINT,local_dir=dest,allow_patterns=selected_download,max_workers=4,token=False)
        files=[]
        for f in selected:
            p=dest/f.rfilename;assert p.is_file() and (f.size is None or p.stat().st_size==f.size),str(p)
            lfs=f.lfs;h=getattr(lfs,"sha256",None) if lfs else None
            actual=sha(p) if h else None
            if h:assert actual==h,"weight digest mismatch "+str(p)
            files.append({"path":f.rfilename,"bytes":p.stat().st_size,"expected_sha256":h,"actual_sha256":actual})
        fs=[dest/"diffusion_pytorch_model.safetensors"] if name=="fun" else sorted((dest/"transformer").glob("*.safetensors"))
        assert fs and all(p.is_file() for p in fs)
        z.update(status="PASS",files=files,parameters=count_safetensors(fs),total_bytes=sum(f["bytes"] for f in files))
    except BaseException as e:z.update(status="FAIL",error=err(e))
    z.update(finished_at=now(),wall_seconds=time.perf_counter()-start);write(out,z);print(name,z["status"],z.get("parameters",{}).get("tensor_elements"),z.get("error",{}).get("message",""),flush=True)
    return z
if __name__=="__main__":
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="";record_shared()
    with cf.ThreadPoolExecutor(max_workers=2) as ex:rs=list(ex.map(worker,REPOS))
    write(X/"reports/assets_done.json",{"status":"PASS" if all(r["status"]=="PASS" for r in rs) else "PARTIAL","at":now(),"models":{k:r["status"] for k,r in zip(REPOS,rs)}})
