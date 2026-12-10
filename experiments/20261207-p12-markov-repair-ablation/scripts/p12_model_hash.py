"""Low-priority read-only SHA256 of all 18 pre-existing model shards.
P6.5 model identity is already pinned by prelaunch size/mtime and metadata hashes.
"""
from common import *
def main():
    m=read(X/"configs/p12_manifest.json");items=[]
    for a in m["qwen_model_shards_stat"]:
        p=Path(a["path"]);s=p.stat();assert s.st_size==a["bytes"] and s.st_mtime_ns==a["mtime_ns"]
        t=time.monotonic();h=sha(p);s=p.stat();assert s.st_size==a["bytes"] and s.st_mtime_ns==a["mtime_ns"]
        items.append({**a,"sha256":h,"hash_seconds":time.monotonic()-t})
        print(now(),p.name,h,flush=True)
    write(X/"configs/qwen_weights_sha256.json",{"status":"PASS","at":now(),"files":items,"note":"SHA256 all 18 frozen shards, prelaunch file stats unchanged during hashing"})
if __name__=="__main__":main()
