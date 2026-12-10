"""Run v2 with a controlled sampling-policy change. Source v2 runtime unchanged."""
from common import *
import argparse,sys
import coding_driver as cd
from bam_schema import scene_schema,patch_schema,visual_schema
from p6_model import request
from p6_prompts import SHOTS,compact
def main():
    p=argparse.ArgumentParser();p.add_argument("--job",type=Path,required=True);a=p.parse_args()
    j=read(a.job);assert j["arm"] in ("v2_nocut","v2_nocut_2shot")
    cd.REMOTE=str(X);assert not cd.LOCAL
    def turn(msgs,folder,phase="initial",cur=None):
        schema=visual_schema() if phase=="visual" else scene_schema() if phase=="initial" else patch_schema(cur)
        return request(msgs,folder,schema=schema,seed=42,phase=phase,vision=phase=="visual")
    cd.qwen_turn=turn
    if j["arm"]=="v2_nocut_2shot":
        def initial(prompt):
            msgs=[{"role":"system","content":cd.SCHEMA}]
            for q,(name,_,_) in zip(("motion","templates"),SHOTS):
                f=X/"artifacts/cpu_checks"/q/"lowered_ir.json";ir=read(f)
                msgs.extend([{"role":"user","content":compact({"task":"INITIAL","prompt":name})},{"role":"assistant","content":compact(ir)}])
            return msgs+[{"role":"user","content":compact({"task":"INITIAL","prompt":prompt})}]
        cd.initial_msgs=initial
    r=cd.coding(j)
    return int(r.get("status")!="PASS")
if __name__=="__main__":raise SystemExit(main())
