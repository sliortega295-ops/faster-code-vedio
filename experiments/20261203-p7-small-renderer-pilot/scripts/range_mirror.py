"""Resume pinned public weight bytes using official ModelScope's HTTP range endpoint.
The HF commit LFS SHA256, not the mirror revision or filename, is authoritative."""
from common import *
import concurrent.futures as cf,threading,shutil,requests,urllib.parse
LANES=threading.BoundedSemaphore(8)
CHUNK=64*1024**2
def fetch(name,f,dest):
    final=dest/f.rfilename
    digest=f.lfs.sha256;size=f.size
    if final.is_file():
        assert final.stat().st_size==size and sha(final)==digest
        return {"path":f.rfilename,"source":"existing exact file","bytes":size}
    repo={"fun":"PAI/Wan2.1-Fun-1.3B-Control","vace":"Wan-AI/Wan2.1-VACE-1.3B-diffusers"}[name]
    url="https://www.modelscope.cn/api/v1/models/"+repo+"/repo?Revision=master&FilePath="+urllib.parse.quote(f.rfilename,safe="/")
    part=final.with_name(final.name+".p7-range.part")
    prog=X/"reports/asset_ranges"/(name+"_"+f.rfilename.replace("/","_")+".json")
    final.parent.mkdir(parents=True,exist_ok=True)
    if prog.exists() and part.exists():
        p=read(prog);assert p["sha256"]==digest and p["size"]==size
        complete=set(p["complete_chunks"]);prefix=p["prefix_bytes"]
    else:
        # Preserve the original incomplete files. Reuse their sequential prefix
        # only if it matches the mirror's first 64KiB; final hash covers all bytes.
        olds=[p for p in (dest/".cache/huggingface/download").rglob("*.incomplete") if digest in p.name and 0<p.stat().st_size<size]
        q=max(olds,key=lambda p:p.stat().st_size) if olds else None
        prefix=0
        if q is not None:
            n=min(65536,q.stat().st_size)
            with requests.get(url,headers={"Range":f"bytes=0-{n-1}","Accept-Encoding":"identity"},timeout=(20,30),stream=True) as r:
                assert r.status_code==206 and r.headers.get("Content-Range")==f"bytes 0-{n-1}/{size}",(r.status_code,r.headers.get("Content-Range"))
                with q.open("rb") as src:
                    if r.content==src.read(n):
                        prefix=q.stat().st_size//CHUNK*CHUNK
        with part.open("wb") as out:
            if prefix:
                with q.open("rb") as inp:
                    left=prefix
                    while left:
                        b=inp.read(min(left,8*1024**2));assert b;out.write(b);left-=len(b)
            out.truncate(size)
        complete=set(range(prefix//CHUNK));p={"status":"DOWNLOADING","repo":repo,"path":f.rfilename,"size":size,"sha256":digest,"prefix_bytes":prefix,"complete_chunks":sorted(complete),"chunks":(size+CHUNK-1)//CHUNK,"started_at":now()};write(prog,p)
    lock=threading.Lock();fd=os.open(part,os.O_RDWR);start=time.monotonic()
    def run(i):
        start_pos=i*CHUNK;end=min(size,start_pos+CHUNK)-1
        for at in range(5):
            try:
                with LANES,requests.get(url,headers={"Range":f"bytes={start_pos}-{end}","Accept-Encoding":"identity"},timeout=(20,90),stream=True) as r:
                    assert r.status_code==206 and r.headers.get("Content-Range")==f"bytes {start_pos}-{end}/{size}",(r.status_code,r.headers.get("Content-Range"))
                    pos=start_pos
                    for b in r.iter_content(1024**2):
                        if b:
                            assert pos+len(b)<=end+1
                            n=os.pwrite(fd,b,pos);assert n==len(b);pos+=n
                    assert pos==end+1,(pos,end+1)
                with lock:
                    complete.add(i);p.update(complete_chunks=sorted(complete),at=now());write(prog,p)
                return
            except Exception as e:
                print(name,f.rfilename,"range retry",i,at,str(e)[:160],flush=True);time.sleep(2*(at+1))
        raise RuntimeError(f"five bounded attempts failed for range {i} in {f.rfilename}")
    try:
        missing=[i for i in range(p["chunks"]) if i not in complete]
        with cf.ThreadPoolExecutor(max_workers=4) as ex:list(ex.map(run,missing))
        os.fsync(fd)
    finally:os.close(fd)
    assert len(complete)==p["chunks"]
    got=sha(part)
    if got!=digest:
        p.update(status="HASH_MISMATCH",observed_sha256=got,at=now());write(prog,p)
        raise ValueError("ModelScope bytes differ from pinned HF digest: "+f.rfilename)
    part.replace(final);p.update(status="PASS",finished_at=now(),wall_seconds=time.monotonic()-start);write(prog,p)
    print(name,f.rfilename,"range download verified",flush=True)
    return {"path":f.rfilename,"source":url,"bytes":size,"prefix_reused_bytes":prefix,"sha256":digest}
