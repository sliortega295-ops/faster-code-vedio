"""Exact P6.5 prepare_phase2.style_ref transformation; only new output path."""
from common import *
from PIL import Image,ImageFilter
import io,random
def mosaic(v,out):
 assert sha(v["path"])==v["sha256"];f=v["frames"]//2
 data=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-v","error","-threads","1","-i",v["path"],"-an","-vf",f"select=eq(n\\,{f})","-frames:v","1","-f","image2pipe","-vcodec","png","-"])
 im=Image.open(io.BytesIO(data)).convert("RGB")
 positive=im.resize((720,408),Image.Resampling.LANCZOS);nx,ny=15,12;tw,th=48,34
 patches=[positive.crop((x*tw,y*th,(x+1)*tw,(y+1)*th)) for y in range(ny) for x in range(nx)]
 ids=list(range(nx*ny));rng=random.Random(42)
 while True:
  rng.shuffle(ids)
  if all(i!=v for i,v in enumerate(ids)):break
 style=Image.new("RGB",(720,408))
 for i,j in enumerate(ids):style.paste(patches[j],((i%nx)*tw,(i//nx)*th))
 style=style.filter(ImageFilter.GaussianBlur(2.5));out=Path(out);out.parent.mkdir(parents=True,exist_ok=True);style.save(out)
 return {"path":str(out),"sha256":sha(out),"source_video_sha256":v["sha256"],"source_frame":f,"grid":[15,12],"permutation_seed":42,"fixed_tiles":0,"blur_radius":2.5}
