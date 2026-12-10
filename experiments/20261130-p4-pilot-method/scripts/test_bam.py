"""Independent synthetic checks, never benchmark samples."""
from common import *
import copy,concurrent.futures,sys
base={"version":"bam4d-1","duration_sec":5.167,"environment":{"ground":True,"background":"gray","ground_color":"tan"},
"objects":[{"id":"orb","label":"moving orb","type":"sphere","size":[.8,.8,.8],"pos":[-1,.4,0],"color_id":"red","support":"ground","keyframes":[{"t_sec":3.5,"pos":[.8,.4,0]}]},
{"id":"block","label":"stationary block","type":"box","size":[.8,.8,.8],"pos":[1.6,.4,0],"color_id":"blue","support":"ground"}],
"camera":{"mode":"orthographic","span":5,"pos":[0,2.5,6],"target":[0,.5,0]},
"events":[{"id":"slide","type":"motion","subjects":["orb"],"start_sec":0,"end_sec":3.5},
{"id":"hit","type":"contact","subjects":["orb","block"],"start_sec":3.0,"end_sec":4.7,"at_sec":3.5,"effects":[{"target":"block","color_id":"cyan"}]}]}
def run(name,ir,ruler2=True):
 folder=X/"artifacts/smoke"/name;folder.mkdir(parents=True,exist_ok=True);write(folder/"ir.json",ir)
 args=["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts/bam_runner.py"),"--ir",str(folder/"ir.json"),"--out",str(folder),"--ruler2",str(int(ruler2)),"--preview"]
 with (folder/"log").open("w") as f:ret=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
 r=read(folder/"validation.json")
 return name,r
small=copy.deepcopy(base);small["objects"]=small["objects"][:1];small["objects"][0].update(size=[.15,.15,.15],pos=[-1,.075,0],keyframes=[{"t_sec":3.5,"pos":[.8,.075,0]}]);small["events"]=small["events"][:1]
short=copy.deepcopy(base);short["events"]=[{"id":"brief","type":"state","subjects":["block"],"start_sec":1,"end_sec":1.167,"at_sec":1.04,"effects":[{"target":"block","color_id":"cyan"}]}]
floating=copy.deepcopy(base);floating["objects"][1]["pos"][1]=1.5
bounce=copy.deepcopy(base);bounce["objects"]=[{"id":"orb","label":"bouncing orb","type":"sphere","size":[.6,.6,.6],"pos":[-1,2,0],"color_id":"red","support":"ground","motion":{"type":"bounce","start_sec":0,"end_sec":5.167,"velocity":[.2,0,0],"gravity":9.8,"restitution":.65}}]
bounce["events"]=[{"id":"bounce","type":"bounce","subjects":["orb"],"start_sec":0,"end_sec":3.0}]
invalid=copy.deepcopy(base);invalid["objects"][0]["type"]="asset"
occl={"version":"bam4d-1","duration_sec":5.167,"environment":{"ground":False},"camera":{"mode":"orthographic","span":5,"pos":[0,1,6],"target":[0,1,0]},
"objects":[{"id":"orb","label":"orb","type":"sphere","size":[.8,.8,.8],"pos":[0,1,0],"color_id":"red","support":"free"},
{"id":"screen","label":"occluding screen","type":"box","size":[1.6,1.6,.2],"pos":[0,1,1],"color_id":"blue","role":"occluder","visible":False,"windows":[[1,2.5]],"keyframes":[{"t_sec":1,"visible":True},{"t_sec":2.5,"visible":False}]}],
"events":[{"id":"hide","type":"occlusion","subjects":["orb","screen"],"start_sec":1,"end_sec":2.5}]}
unoccl=copy.deepcopy(occl);unoccl["events"]=[{"id":"hold","type":"hold","subjects":["orb"],"start_sec":0,"end_sec":5.167}]
split=copy.deepcopy(base);split["objects"]=[{"id":"body","label":"body","type":"box","size":[1,.8,.8],"pos":[0,.4,0],"color_id":"white","support":"ground","windows":[[0,1.25]]},
{"id":"left","label":"left fragment","type":"box","size":[.5,.8,.8],"pos":[-.3,.4,0],"color_id":"white","support":"ground","visible":False,"windows":[[1.25,5.167]],"keyframes":[{"t_sec":1.25,"pos":[-.3,.4,0]},{"t_sec":3,"pos":[-1,.4,0]}]},
{"id":"right","label":"right fragment","type":"box","size":[.5,.8,.8],"pos":[.3,.4,0],"color_id":"white","support":"ground","visible":False,"windows":[[1.25,5.167]],"keyframes":[{"t_sec":1.25,"pos":[.3,.4,0]},{"t_sec":3,"pos":[1,.4,0]}]}]
split["events"]=[{"id":"break","type":"split","subjects":["body","left","right"],"start_sec":1,"end_sec":3.5,"at_sec":1.25,"evidence":["left","right"],"effects":[{"target":"body","visible":False},{"target":"left","visible":True},{"target":"right","visible":True}]}]
tasks=[("good",base,True),("small",small,True),("short",short,True),("short_no_ruler2",short,False),("float",floating,True),("bounce",bounce,True),("invalid",invalid,True),
("occlusion",occl,True),("unannounced_occlusion",unoccl,True),("split",split,True)]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:results=dict(f.result() for f in [pool.submit(run,*a) for a in tasks])
def yes(n):
 z=results[n];return z.get("status")=="PASS" and z.get("gate_pass") is True
checks={"good":yes("good"),"small_rejected":not yes("small") and results["small"].get("world",{}).get("pass") and not results["small"].get("projection",{}).get("pass"),
"short_rejected":not yes("short") and results["short"].get("world",{}).get("pass"),"short_without_ruler2":yes("short_no_ruler2"),
"float_rejected":not results["float"].get("world",{}).get("pass",True),"bounce":yes("bounce"),"invalid_rejected":results["invalid"]["status"]=="INVALID_IR",
"declared_occlusion":yes("occlusion"),"unannounced_occlusion":not yes("unannounced_occlusion") and results["unannounced_occlusion"].get("world",{}).get("pass"),"split":yes("split")}
print("checks",checks,flush=True)
for n,r in results.items():print(n,r.get("status"),r.get("gate_pass"),"world",r.get("world",{}).get("wall_seconds"),"projection",r.get("projection",{}).get("wall_seconds"),r.get("diagnostics"),flush=True)
if checks["good"]:
 folder=X/"artifacts/smoke/good"
 ret=subprocess.run(["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts/bam_runner.py"),"--ir",str(folder/"ir.json"),"--out",str(folder),"--mode","render"],capture_output=True,text=True);print(ret.stdout,ret.stderr[-800:])
 checks["video"]=ret.returncode==0 and read(folder/"render.json")["status"]=="PASS"
r={"status":"PASS" if all(checks.values()) else "FAIL","checks":checks,"at":now(),"scenes":{n:{"status":r["status"],"gate_pass":r.get("gate_pass"),"world_seconds":r.get("world",{}).get("wall_seconds"),"projection_seconds":r.get("projection",{}).get("wall_seconds"),"diagnostic_tokens":r.get("diagnostic_tokens")} for n,r in results.items()}}
write(X/"reports/bam_smoke.json",r)
raise SystemExit(r["status"]!="PASS")
