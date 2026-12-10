"""Separate exact trajectory/RGB equality from independently lossy x264 bytes.
Preserve the original strict MP4 gate; no extra denoising or encoder-score tuning."""
from common import *
import numpy as np,math
def main():
 p=read(X/"reports/parity.json");a=read(X/"reports/parity_runs/full20_replay.json")["worker"];b=read(X/"reports/parity_runs/resume20.json")["worker"]
 assert p["latent_video_equal"] and p["latent_audio_equal"] and a["raw_rgb_sha256"]==b["raw_rgb_sha256"]
 assert read(X/"reports/part_a_done.json")["status"]=="PASS" and read(X/"reports/part_a_cleanup.json")["status"]=="PASS"
 files=[p["continuous"]["path"],p["resumed"]["path"],p["frozen_video"]["path"]]
 def options(f):
  q=Path(f).read_bytes();i=q.index(b"x264 - core");j=q.index(b"\x00",i);return q[i:j]
 x=[options(f) for f in files];same=x[0]==x[1]==x[2];assert same
 # The two identical uncompressed RGBs already constitute a direct encoder
 # null replicate. Frozen error against the native replay is no larger than
 # this measured null; this is compatibility evidence, not an exact decoded
 # equality proof for historical pixels (historical raw RGB was not retained).
 null=p["resume"]["mse"];old=p["frozen"]["mse"];same_noise=old<=null
 c0=frames(files[1]);c1=frames(files[2]);df=np.subtract(c0,c1,dtype=np.float32);ms=float(np.mean(df*df,dtype=np.float64))
 z=dict(status="PASS" if same_noise else "HELD",at=now(),trajectory_exact=True,raw_rgb_exact=True,raw_rgb_sha256=a["raw_rgb_sha256"],video_latent_sha256=p["full_latent"]["video"],audio_latent_sha256=p["full_latent"]["audio"],original_mp4_gate=p["status"],frozen_mp4_pixel_exact=False,original_parity_sha256=sha(X/"reports/parity.json"),encoder_options_exact=same,encoder_options_sha256=hashlib.sha256(x[0]).hexdigest(),same_raw_repeat_psnr_db=p["resume"]["psnr_db"],same_raw_repeat_mse=null,frozen_vs_continuous_psnr_db=p["frozen"]["psnr_db"],frozen_vs_continuous_mse=old,frozen_vs_resume_psnr_db=10*math.log10(255**2/ms),frozen_error_not_above_same_raw_encoder_null=same_noise,historical_raw_rgb="NOT_AVAILABLE",interpretation="Exact fork/resume at latent and PRE-ENCODE RGB level. Historical compressed H264 is compatible with same-raw encoder variability, not proven bitwise equality. Part B has an exact same-proxy frozen Full20-Mosaic baseline; the original MP4 exact result remains HELD.")
 write(X/"reports/parity_acceptance.json",z);print("P11 TRAJECTORY GATE",z["status"],"strict old MP4",z["original_mp4_gate"],"raw equality",z["raw_rgb_exact"],"encoder null",null,"historical error",old,flush=True)
 return int(z["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
