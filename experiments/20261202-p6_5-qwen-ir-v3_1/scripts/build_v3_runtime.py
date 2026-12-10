"""Create instrumented v3 runtime from the immutable v2 source plus an extension."""
from pathlib import Path
import hashlib
x=Path(__file__).resolve().parent
src=(x/"bam4d.js").read_text()
edits=[
("let count=new Map(),cells=new Map();","let count=new Map(),cells=new Map(),centers=new Map();"),
("cells.set(u.id,new Uint16Array(cellN));","cells.set(u.id,new Uint16Array(cellN));centers.set(u.id,[0,0]);"),
("count.set(id,count.get(id)+1);cells.get(id)[c]++;","count.set(id,count.get(id)+1);cells.get(id)[c]++;let cp=centers.get(id);cp[0]+=x*2+1;cp[1]+=(this.ih-1-y)*2+1;"),
("cells_any:any,cells_25pct:major,expected,","centroid_px:actual?centers.get(id).map(v=>round(v/actual)):null,cells_any:any,cells_25pct:major,expected,")
]
for a,b in edits:
    if src.count(a)!=1:raise ValueError("frozen v2 changed: "+a)
    src=src.replace(a,b)
(x/"bam4d_v3_runtime.js").write_text(src+"\n"+(x/"v3_runtime_extension.js").read_text())
print("v2 original",hashlib.sha256((x/"bam4d.js").read_bytes()).hexdigest(),"v3 runtime",hashlib.sha256((x/"bam4d_v3_runtime.js").read_bytes()).hexdigest())
