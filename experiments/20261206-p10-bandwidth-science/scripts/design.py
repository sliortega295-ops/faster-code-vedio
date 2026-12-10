"""CPU-only preregistration. Exact planned arms; no score-based selection."""
from common import *
import re
SEEDS=[42,2027]
# Four semantic environments per stratum. No violent/game reenactments or assets.
E1=[
 ("multisubject","orange fruit","orange","kitchen","lift",0xff8c20,0x30bbea),
 ("multisubject","bowling ball","blue","bowling","occlude",0x2765dc,0xf0d541),
 ("multisubject","tennis ball","yellow","sports","lift",0xf1d936,0x32c9e0),
 ("multisubject","apple","red","market","occlude",0xdc3538,0x22bde0),
 ("contrast","ping pong ball","cream","laboratory","color",0xd8d1b4,0x21bfd5),
 ("contrast","ceramic bead","red","workshop","lift",0xb14940,0x21bce0),
 ("contrast","round ornament","peach","living","color",0xe6af98,0x2caddf),
 ("contrast","marble","navy blue","studio","occlude",0x28436d,0xefd447),
 ("moving_texture","exercise ball","purple","gym","occlude",0x944ab9,0x22bfe4),
 ("moving_texture","marble","orange","conveyor","shift",0xee8a27,0x28bbd8),
 ("moving_texture","rubber ball","red","playroom","lift",0xe03a36,0x22c2ee),
 ("moving_texture","practice ball","green","garden","occlude",0x3da351,0xe9b333),
 ("mixed","decorative sphere","teal","gallery","color",0x309d9c,0xe65ba9),
 ("mixed","round toy ball","blue","nursery","shift",0x3864df,0xeabd34),
 ("mixed","round fruit","golden yellow","pantry","color",0xf0b731,0x23b9d9),
 ("mixed","ceramic sphere","purple","pottery","lift",0x8e50ae,0x2cbee6),
]
# Six disjoint source families per half (a/b collapsed to a). Two other
# families (gaming, bullet_time) are not in this preregistered benign set.
CVB=[
 ("architectural_cinematics_01","A modern double-height loft with windows, sofa, floating staircase and mezzanine. The camera travels from the lower floor around the sofa, rises beside the staircase and reveals the mezzanine.","wall"),
 ("physical_grounding_01","A tabletop row of dominoes follows a raised bridge in a modern room. The dominoes fall in a continuous chain; the camera shows the causal sequence.","table"),
 ("product_cinematography_01","A premium product video of a black sports car with wheels and red brake accents in a studio. The camera moves around the stationary car, showing the body and wheels.","car"),
 ("robotics_simulation_01_a","A single articulated humanoid robot walks along a route through a laboratory with workbenches and instruments toward a glass exit. The camera follows the scene layout and robot movement.","workbench"),
 ("scene_world_editing_01_a","A home office contains a desk, shelves, window and a wooden chair beside the window. Furniture stays fixed as the camera moves through the room.","desk"),
 ("trajectory_variation_01_a","A hospital lobby with seating island, reception and elevators. A quadruped robot travels from the entrance around the seating island toward the elevator. The scene and camera follow the supplied spatial route.","reception desk"),
 ("architectural_cinematics_02","A courtyard house surrounds a central tree. The camera travels from a hallway into the courtyard, circles the tree and moves into the opposite living wing.","wall"),
 ("physical_grounding_02","A rolling bowling ball tips a plank onto a seesaw, launching a small ball toward a hanging bell. The camera shows the sequence on the tabletop.","table"),
 ("product_cinematography_02","A premium product video of a white sneaker on a circular pedestal. The camera moves from a full view toward the different surfaces of the shoe.","shoe"),
 ("robotics_simulation_02_a","A silver-and-white articulated humanoid robot follows a route in a laboratory with a central workbench, cabinets, stools and glass exit. The camera shows the robot and room layout.","workbench"),
 ("scene_world_editing_02_a","Two connected art-gallery rooms are separated by a rounded arch. Exhibits and furnishings remain stationary while the moving camera reveals the rear room through the arch.","wall"),
 ("trajectory_variation_02_a","A sculpture gallery with four central pedestals and surrounding exhibits. A quadruped robot follows a weaving route between the pedestals as the camera moves through the gallery.","pedestal"),
]
E2_SYN=[("cabinet","cabinet door",0xa68460,"workshop"),("suitcase","suitcase",0x5575aa,"studio"),("chest","wooden chest",0xab7952,"living"),("appliance","refrigerator door",0x7f9ca6,"kitchen"),
 ("book","book cover",0x8b6eab,"gallery"),("tile","ceramic tile",0x699e95,"pottery"),("crate","storage crate",0xa1754f,"conveyor"),("notice","display board",0x8d9980,"laboratory")]
# Identity-critical silhouette ablation is deliberately separate from E2 same-mask arms.
IDENTITY=[("sheep","sheep","ellipsoid","A single sheep stands beside a low fence in a pasture. The camera gently observes the animal."),
 ("chair","chair","box","A single wooden chair sits in a room. The camera gently observes the chair."),
 ("suitcase","wheeled suitcase","box","A wheeled rolling suitcase moves a short distance across a studio floor. The camera observes the suitcase."),
 ("teapot","teapot","sphere","A single ceramic teapot sits on a table. The camera gently observes the teapot.")]
def build():
 blocks=[];sources=[];jobs=[]
 def add_source(block,v,params,task):
  sid=block["id"]+"__"+v
  s={"id":sid,"block":block["id"],"part":block["part"],"probe":block["probe"],"task":task,"scene_kind":block["scene_kind"],"scene":block["scene"],"params":params}
  sources.append(s);return sid
 def add_jobs(block,source,keep,prompt,task,label,ref=False,binding=None,exp=None):
  for seed in SEEDS:
   jid=f'{exp or block["probe"]}__{block["id"]}__{label}__k{keep:02d}__s{seed}'
   jobs.append(dict(id=jid,probe=exp or block["probe"],block=block["id"],part=block["part"],source_id=source,keep=keep,seed=seed,prompt=prompt,task=task,variant=label,reference="style_mosaic" if ref else None,**(binding or {})))
 for i,(stratum,obj,color,env,event,base,alt) in enumerate(E1):
  part=1 if i%4<2 else 2; phase=(2*(i//4)+i%2)%4
  b=dict(id=f"E1b{i+1:02d}",probe="E1",part=part,scene_kind="synthetic",scene=env,stratum=stratum,target_label=obj,base_color=base,alt_color=alt,event_type=event,event_start=60+phase,
  spatial_prompt=f"A {color} {obj} moves steadily from left to right through a {env} scene. Keep the same object, preserve the other objects and show its motion.",
  temporal_prompt=f"A {color} {obj} moves steadily from left to right through a {env} scene. "+{"lift":"The object is briefly lifted, then returns to its original level.","shift":"The object briefly shifts sideways, then returns to its original path.","occlude":"The object briefly passes behind a moving panel and reappears.","color":"The object briefly changes color, then returns to its original color."}[event]+" Preserve the other objects.")
  blocks.append(b)
  for d in (16,32,48,96):
   s=add_source(b,f"d{d:03d}",dict(diameter=d,duration=0),"spatial")
   add_jobs(b,s,5,b["spatial_prompt"],"spatial",f"d{d:03d}",binding=dict(diameter=d))
  add_jobs(b,b["id"]+"__d096",0,b["spatial_prompt"],"spatial","spatial_no_proxy")
  for f in (2,4,8,16):
   s=add_source(b,f"t{f:02d}",dict(diameter=96,duration=f),"temporal")
   add_jobs(b,s,5,b["temporal_prompt"],"temporal",f"t{f:02d}",binding=dict(duration=f))
  add_jobs(b,b["id"]+"__t16",0,b["temporal_prompt"],"temporal","temporal_no_proxy")
 # Four official CVB families and four procedural scene families per half.
 # CPU-only surface eligibility is locked before GPU launch; no per-score selection.
 e2=[]
 for part in (1,2):
  for idx in (0,2,4,5):
   name,prompt,noun=CVB[(part-1)*6+idx]
   e2.append((part,"cvb",name,prompt,noun,None))
  for shape,noun,color,env in E2_SYN[(part-1)*4:part*4]:
   e2.append((part,"synthetic",shape,f"A {noun} in a clean {env} scene. A gentle camera view shows the same object and its surface while preserving its shape and surroundings.",noun,dict(color=color,environment=env)))
 for i,(part,kind,scene,prompt,noun,extra) in enumerate(e2):
  b=dict(id=f"E2b{i+1:02d}",probe="E2",part=part,scene_kind=kind,scene=scene,target_label=noun,prompt=prompt,relief_amp=.65,**(extra or {}))
  blocks.append(b)
  for lam in (8,16,32,64):
   for sign,sgn in ((1,"A"),(-1,"B")):
    label=f"w{lam:02d}{sgn}"
    s=add_source(b,label,dict(wavelength=lam,sign=sign),"frequency")
    add_jobs(b,s,5,prompt,"frequency",label,binding=dict(wavelength=lam,sign=sign))
  add_jobs(b,b["id"]+"__w64A",0,prompt,"frequency","no_proxy")
  # E3 six preregistered blocks: two CVB and one synthetic per half.
  if i%8 in (0,2,4):
   for lam in (8,64):
    for sign,sgn in ((1,"A"),(-1,"B")):
     label=f"w{lam:02d}{sgn}"
     for k in (10,20):
      add_jobs(b,b["id"]+"__"+label,k,prompt,"frequency",label,binding=dict(wavelength=lam,sign=sign,source_probe="E2"),exp="E3")
 for i,(scene,prompt,noun) in enumerate(CVB):
  b=dict(id=f"E4b{i+1:02d}",probe="E4",part=1 if i<6 else 2,scene_kind="cvb",scene=scene,prompt=prompt,target_label=noun)
  blocks.append(b)
  for f in ("B0","F_pbr","F_tex","F_light_flip","F_shadow256","F_shadow2048"):
   s=add_source(b,f,dict(factor=f),"material")
   for ref in (False,True):
    add_jobs(b,s,5,prompt,"material",f+("_ref" if ref else "_none"),ref,binding=dict(factor=f))
 for i,(shape,noun,alt,prompt) in enumerate(IDENTITY):
  b=dict(id=f"IDb{i+1:02d}",probe="ID",part=1,scene_kind="synthetic",scene=shape,prompt=prompt,target_label=noun,alternative_label=alt)
  blocks.append(b)
  for variant in ("detailed","simplified"):
   s=add_source(b,variant,dict(identity=variant),"identity")
   add_jobs(b,s,5,prompt,"identity",variant)
 source_files={}
 for scene,_,_ in CVB:
  for p in sorted((DATA/"Programs"/scene).rglob("*")):
   if p.is_file():source_files[str(p)]=sha(p)
  p=DATA/"Cases"/scene/"prompt.txt"
  source_files[str(p)]=sha(p)
 for p in sorted((DATA/"Programs/shared").rglob("*")):
  if p.is_file():source_files[str(p)]=sha(p)
 counts={str(part):{exp:sum(j["part"]==part and j["probe"]==exp for j in jobs) for exp in ("E1","E2","E3","E4","ID")} for part in (1,2)}
 assert counts["1"]=={"E1":160,"E2":144,"E3":48,"E4":144,"ID":16},counts
 assert counts["2"]=={"E1":160,"E2":144,"E3":48,"E4":144,"ID":0},counts
 assert len(set(j["id"] for j in jobs))==len(jobs)
 assert len(set(s["id"] for s in sources))==len(sources)
 return dict(stage="P10",status="CPU_PRE_REGISTRATION",protocol=dict(model=str(D/"models/MiniMax-H3-ref2va"),workflow="ref2va only including keep0",steps=20,scheduler_input_steps=21,shift=[12,3],shape=[W,H,N,FPS],seeds=SEEDS,
 style_reference="independent procedural color/texture mosaic; no target or target layout",reference_short_edge="unchanged official setting",part1_only=True,excluded=["all GPU 0 and 6; GPU 1,2,3,4,5,7 strict idle admission"],
 surface_preset="CPU inventory: choose reproducible opaque mesh interior with sufficient projected area/width over fixed 5 sampled frames; clip to visible foreground. Target choice frozen prior to GPU. Real normal-field shading modulation, no vertex displacement; label accordingly.",
 metric_plan="All E1 frames; E2/E3 signed source difference projected on independently registered object ROI; report valid and failed registrations; E4 geometry-only source mask and matched source illumination profile; block paired cluster bootstrap; independent semantic and appearance audit",source_codec="fresh SwiftShader Three.js, 960x544x124, H264 yuv420p CRF12"),counts=counts,blocks=blocks,sources=sources,jobs=jobs,official_source_hashes=source_files,created_at=now())
if __name__=="__main__":
 p=X/"configs/design.json"
 assert not (X/"configs/p10_manifest.json").exists(),"Final manifest immutable"
 z=build();write(p,z);print(z["counts"],"source variants",len(z["sources"]),flush=True)
