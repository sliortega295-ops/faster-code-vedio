"""Fix actual visible official surface before any H3 outcomes; freeze Part 2 too."""
from common import *
# Each choice is an opaque visible mesh in the inventory; selection from input
# geometry and semantic surface inspection only. No generation/score existed.
choices={"E2b01":("r.2","right concrete wall","wall"),"E2b02":("r.12.0","car body","car"),"E2b03":("r.0.14.0","desk top","desk"),"E2b04":("r.0.157.7","main entrance sign","sign"),
"E2b09":("r.0.10","exterior wall","wall"),"E2b10":("r.0.2","sneaker upper","shoe"),"E2b11":("r.1.0.0","plaster arch","arch"),"E2b12":("r.0.334.0","gallery pedestal","pedestal")}
def main():
 out=X/"configs/p10_manifest.json";assert not out.exists()
 m=read(X/"configs/design.json");bmap={b["id"]:b for b in m["blocks"]}
 for bid,(path,desc,label) in choices.items():
  inv=X/"artifacts/inventory"/bid/"inventory.json";z=read(inv)
  a=next(x for x in z["candidates"] if x["path"]==path);assert a["valid_samples"]>=3
  b=bmap[bid];b.update(target_path=path,target_surface=desc,target_label=label,inventory_sha256=sha(inv),selection={"method":"visible opaque semantic surface; fixed prior to full source validation","candidate":a})
  b["prompt"]+=f" Keep the {desc} recognizable."
  for j in m["jobs"]:
   if j["block"]==bid:j["prompt"]=b["prompt"]
 m["status"]="PRE_REGISTERED";m["frozen_at"]=now();m["reference"]=read(X/"configs/style_reference.json")
 m["qa_thresholds"]={
 "E1":{"max_relative_diameter_error":.05,"event_IoU":1.0,"required_pose_consistency":"all frames, target expected displacement only"},
 "E2":{"equal_full_mask_bytes_each_frame":True,"exact_pose_camera_geometry_digest":True,"min_valid_frames":100,"min_interior_area":500,"min_width":64,"median_diff_rms_8bit":4,"median_harmonic_r2":.20,"erosion_px":3,"harmonic_template":"row-local sine/cosine fit at specified projected wavelength, phase position recorded; luminance A-B after H264 decode"},
 "E4":{"equal_full_mask_bytes_each_frame":True,"exact_pose_camera_geometry_digest":True,"median_difference_rms_8bit_floor":.5,"min_fraction_changed":.001,"light_centroid_pair_median_separation_px":20,"light_centroid_flip_frame_fraction":.5,"centroid_center":"geometry foreground pixel centroid; area-weighted linear 8bit luma, B0 left and mirrored right"},
 "ID":{"min_projected_diameter_px":128,"required_semantic_shape_difference":True}}
 m["source_implementation_hashes"]={str(X/"scripts"/n):sha(X/"scripts"/n) for n in ("design.py","freeze.py","make_reference.py","runtime.js","synthetic.js","render_source.py","common.py")}
 m["audit_policy"]="CPU only. If a manipulation fails, preserve original receipts, document implementation-only amendment, re-render affected variants and validate before GPU. No score-based selection. Part2 remains frozen and never queued."
 write(out,m);print("FROZEN",sha(out),m["counts"],flush=True)
if __name__=="__main__":main()
