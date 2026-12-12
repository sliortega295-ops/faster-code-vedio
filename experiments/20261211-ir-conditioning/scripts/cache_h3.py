"""Stage an official, pinned H3 checkout on shared storage. CPU only. No auth or model execution."""
import argparse
import concurrent.futures
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

CONFIG_SHA = '666b34e093cb8f5e6780cd3870b4700326c45e8ad4ed24d213e98fa5e198ce3f'
HELPER_SHA = '77b6716f03e881bfcaff4abcfb72ba39b56af0204dd14cb2b2403cd9e8bdceb7'

def check(ok, reason):
    if not ok:
        raise ValueError(reason)

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(8*1024*1024), b''):
            h.update(block)
    return h.hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True,help='Dedicated shared project root, containing deps/CodeVideoModel')
    parser.add_argument('--download',action='store_true',help='Opt into up to 210 GB from the official model host')
    parser.add_argument('--jobs',type=int,choices=[1,2,3],default=2)
    args=parser.parse_args()
    root=args.root.resolve()
    src=root/'deps'/'CodeVideoModel'
    manifest=src/'configs'/'h3_checkpoint.json'
    helper=src/'download_h3.py'
    check(digest(manifest)==CONFIG_SHA and digest(helper)==HELPER_SHA,'upstream source mismatch')
    spec=json.loads(manifest.read_bytes())
    sizes=json.loads((Path(__file__).resolve().parents[1]/'configs/h3_file_sizes.json').read_bytes())
    hashes=dict(spec['files_sha256'])
    check(set(hashes)|{'LICENSE'}==set(sizes),'component list mismatch')
    check(sum(sizes[k] for k in hashes)==210331706390,'component size mismatch')
    names=sorted(sizes,key=lambda n: sizes[n])
    names.insert(0,'modular_model_index.json')
    hashes[names[0]]=spec['modular_index_sha256']
    hashes['LICENSE']='59b99642b95ea21630e311198ddbfffbfe05aadba0c2f5d884cbdf4efcc90f44'
    print('Pinned',spec['repo'],spec['revision'],len(hashes),'hashes including the license.',flush=True)
    if not args.download:
        return
    out=root/'models'/'MiniMax-H3-ref2va'
    tmp=root/'cache'/'h3_download'
    receipt=root/'reports'/'h3_cache.json'
    for p in (tmp,out,receipt.parent):
        p.mkdir(exist_ok=True,parents=True)
    lock=(tmp/'staging.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
    check(shutil.disk_usage(out).free>245_000_000_000,'insufficient space on shared disk')
    url='https://huggingface.co/'+spec['repo']+'/resolve/'+spec['revision']+'/'
    start=time.time()
    results={}
    def save(status):
        doc=dict(status=status,model=spec['repo'],revision=spec['revision'],started=start,
                 updated=time.time(),completed=len(results),expected=len(names),
                 verified_bytes=sum(r['size'] for r in results.values()),files=results)
        temp=receipt.with_suffix('.tmp')
        temp.write_text(json.dumps(doc,indent=2)+'\n')
        os.replace(temp,receipt)
    def fetch(name):
        target=(tmp if name=='modular_model_index.json' else out)/name
        target.parent.mkdir(exist_ok=True,parents=True)
        part=tmp/(name.replace('/','--')+'.part')
        expected=hashes.get(name)
        def matches(f):
            if not f.is_file() or (name in sizes and f.stat().st_size!=sizes[name]):
                return False
            return expected is None or digest(f)==expected
        if target.exists():
            check(matches(target),'refusing to overwrite mismatched file '+name)
        else:
            for attempt in range(6):
                if matches(part):
                    break
                if part.exists() and (name not in sizes or part.stat().st_size>=sizes[name]):
                    part.unlink()
                cmd=['curl','-q','-fsSL','--proto','=https','--proto-redir','=https',
                     '--connect-timeout','22','--speed-time','120','--speed-limit','4096',
                     '--max-time','2700','--continue-at','-','--output',str(part),url+name]
                ret=subprocess.run(cmd,stderr=subprocess.PIPE)
                if ret.returncode==0 and (name not in sizes or part.stat().st_size==sizes[name]):
                    break
                print('retry',name,attempt+1,ret.returncode,flush=True)
                if ret.returncode==33 and part.exists():
                    part.unlink()
                time.sleep(min(60,3**attempt))
            check(matches(part),'transfer or checksum failure '+name)
            os.replace(part,target)
        return dict(size=target.stat().st_size,sha256=expected,integrity='sha256' if expected else 'size_only')
    save('STAGING')
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            tasks={pool.submit(fetch,k):k for k in names}
            for job in concurrent.futures.as_completed(tasks):
                name=tasks[job]
                try:
                    results[name]=job.result()
                    print('verified',len(results),name,flush=True)
                except Exception as e:
                    print('FAILED',name,str(e)[:150],flush=True)
                save('STAGING')
        check(len(results)==len(names),'incomplete; rerun to resume')
        imp=importlib.util.spec_from_file_location('pinned_download_h3',helper)
        mod=importlib.util.module_from_spec(imp)
        imp.loader.exec_module(mod)
        if not (out/names[0]).exists():
            mod.localize_index(tmp/names[0],out,spec)
        mod.verify_index(out,spec)
        save('PASS')
        print('Full checkpoint hashes and localized component index verified',flush=True)
    except BaseException:
        save('INCOMPLETE')
        raise

if __name__=='__main__':
    main()
