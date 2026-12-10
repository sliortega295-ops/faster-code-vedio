"""Descriptive pixel-level appearance carryover check, separate from frozen scores."""
from common import *
import numpy as np,statistics,math
from p5_eval_common import sample
def main():
    m=read(X/"configs/p7_manifest.json")
    jobs=read(X/"configs/render_jobs.json");rows=[]
    for j in jobs:
        p=Path(j["receipt"])
        if not p.exists():continue
        r=read(p)
        if r["status"]!="PASS":continue
        _,a=sample(j,j["proxy"],8,(320,184));_,b=sample(j,r["worker"]["video"],8,(320,184))
        diff=np.abs(a.astype(np.float32)-b.astype(np.float32));mse=float(np.mean(diff**2))
        rows.append({"pilot":j["pilot"],"method":j["method"],"rgb_proxy_mae_0_255":float(diff.mean()),"fraction_pixels_all_channels_within_10":float((diff.max(axis=-1)<=10).mean()),"rgb_psnr_db":10*math.log10(255**2/mse) if mse>0 else None,"note":"Aligned normalized-time samples at 320x184; describes carryover, not a correctness or realism metric"})
    agg={}
    for k in set(r["method"] for r in rows):
        q=[r for r in rows if r["method"]==k];agg[k]={"n":len(q),"mean_rgb_mae_0_255":statistics.mean(r["rgb_proxy_mae_0_255"] for r in q),"mean_fraction_within_10":statistics.mean(r["fraction_pixels_all_channels_within_10"] for r in q)}
    write(X/"reports/proxy_copy_diagnostic.json",{"status":"PASS","rows":rows,"aggregates":agg});print(agg)
if __name__=="__main__":main()
