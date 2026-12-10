from common import *
import shutil
html='''<!doctype html><html><head><meta charset="utf-8"><title>Controlled single-target scene</title><style>html,body{margin:0;padding:0;background:#c1c1c1;overflow:hidden;}canvas{display:block;width:960px;height:544px;}</style></head><body><canvas width="960" height="544"></canvas><script type="module" src="./scene.js"></script></body></html>'''
rows=[]
for sweep,bins in (("spatial",(16,32,64,96,160)),("temporal",(2,4,8,16))):
    for p in bins:
        case=f"spatial_d{p:03d}" if sweep=="spatial" else f"temporal_f{p:02d}"
        cfg=dict(sweep=sweep,diameter_px=p if sweep=="spatial" else 160,event_frames=0 if sweep=="spatial" else p,event_start_frame=60)
        dest=X/"artifacts/scenes/B"/case/"case";dest.mkdir(parents=True,exist_ok=True)
        (dest/"index.html").write_text(html)
        shutil.copyfile(X/"scripts/synthetic_scene.js",dest/"scene.js")
        write(dest/"config.json",cfg)
        rows.append(dict(case=case,config=cfg,config_sha256=sha(dest/"config.json"),source_sha256=sha(dest/"scene.js")))
write(X/"configs/synthetic_cases.json",rows)
assert len(rows)==9
print("Staged",len(rows),"controlled bins",flush=True)
