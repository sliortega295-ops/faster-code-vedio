"""Independent style carrier: a mosaic of abstract photographic material swatches, no layout."""
from common import *
from PIL import Image,ImageFilter
import numpy as np
def main():
 p=X/"artifacts/style_reference.png";r=np.random.default_rng(20261206)
 cols,rows=15,12;arr=np.zeros((H,W,3),np.uint8)
 # These fixed neutral material swatches are defined independent of all scenes.
 palette=np.array([[151,145,131],[182,171,151],[108,120,128],[166,170,166],[128,110,96],[201,193,178],[100,112,105],[84,91,103]],dtype=float)
 for y in range(rows):
  for x in range(cols):
   ya,yb=round(y*H/rows),round((y+1)*H/rows);xa,xb=round(x*W/cols),round((x+1)*W/cols)
   hh,ww=yb-ya,xb-xa;base=palette[r.integers(len(palette))];n=r.normal(0,9,(hh,ww,1));grad=np.linspace(-7,7,ww)[None,:,None]
   arr[ya:yb,xa:xb]=np.clip(base+n+grad,0,255).astype(np.uint8)
 Image.fromarray(arr).filter(ImageFilter.GaussianBlur(4)).save(p)
 write(X/"configs/style_reference.json",dict(path=str(p),sha256=sha(p),size=[W,H],seed=20261206,content="abstract texture/color swatches; no original scene, no object, no prompt, no target layout; hashed before generation"))
if __name__=="__main__":main()
