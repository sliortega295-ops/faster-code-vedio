from p15_common import *
from cvm import evaluation as ev
from PIL import Image,ImageDraw
import io,base64
p1=read(X/"reports/p1_summary.json")
old={r["id"]:r for r in p1["runs"]}
for case,label in CASES.items():
    paths=[("Canonical proxy",DATA/"Cases"/case/"code_video.mp4"),
           ("H3 20 keep0",Path(old[f"h3__{case}__keep0"]["worker"]["video"]["path"])),
           ("Turbo 8 keep0",Path(read(R15/f"turbo8__{case}__keep0.json")["worker"]["video"]["path"])),
           ("H3 20 keep5",Path(old[f"h3__{case}__keep5"]["worker"]["video"]["path"])),
           ("Turbo 8 keep2",Path(read(R15/f"turbo8__{case}__keep2.json")["worker"]["video"]["path"])),
           ("EdenLive 5B",Path(old[f"edenlive__{case}"]["worker"]["video"]["path"]))]
    tw,th=320,188;sheet=Image.new("RGB",(5*tw,40+len(paths)*(th+22)),"white");draw=ImageDraw.Draw(sheet)
    draw.text((8,12),f"{label} | five normalized progress stills (0%,25%,50%,75%,100%)",fill="black")
    for i,(method,path) in enumerate(paths):
        v=ev.probe(path);y=40+i*(th+22)
        draw.text((8,y),f"{method} | {v['width']}x{v['height']} / {v['frames']} frames",fill="black")
        for j in range(5):
            idx=round(j*(int(v["frames"])-1)/4)
            part=ev.style_part(path,ev.CONFIG,idx)
            b=base64.b64decode(part["image_url"]["url"].split(",",1)[1])
            with Image.open(io.BytesIO(b)) as im:
                im=im.convert("RGB");im.thumbnail((tw-6,th-6))
                sheet.paste(im,(j*tw+(tw-im.width)//2,y+20+(th-im.height)//2))
    out=P15/"previews"/f"{case}_comparison.png";out.parent.mkdir(parents=True,exist_ok=True)
    sheet.save(out,optimize=True);print(out,out.stat().st_size,flush=True)

