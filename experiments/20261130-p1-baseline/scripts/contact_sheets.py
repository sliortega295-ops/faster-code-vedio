from common import *
import io,base64
from PIL import Image,ImageDraw
from cvm import evaluation as ev
for case,label in CASES.items():
    sources=[("Official proxy",DATA/"Cases"/case/"code_video.mp4")]
    for keep in (0,5):
        r=read(X/"reports/runs"/f"h3__{case}__keep{keep}.json")
        sources.append((f"H3 keep={keep}",Path(r["worker"]["video"]["path"])))
    r=read(X/"reports/runs"/f"edenlive__{case}.json")
    sources.append(("EdenLive 5B",Path(r["worker"]["video"]["path"])))
    tilew,tileh=320,188
    sheet=Image.new("RGB",(5*tilew,40+len(sources)*(tileh+22)),"#ffffff")
    draw=ImageDraw.Draw(sheet)
    draw.text((10,12),f"{label}: normalized progress, 0 / 25 / 50 / 75 / 100 percent",fill="#151515")
    for row,(method,path) in enumerate(sources):
        m=ev.probe(path)
        y=40+row*(tileh+22);draw.text((7,y),f"{method} | {m['width']}x{m['height']} | {m['frames']} frames / {m['fps']:g} FPS",fill="#111111")
        for col,j in enumerate(range(5)):
            frame=round(j*(int(m["frames"])-1)/4)
            part=ev.style_part(path,ev.CONFIG,frame)
            b=base64.b64decode(part["image_url"]["url"].split(",",1)[1])
            with Image.open(io.BytesIO(b)) as im:
                im=im.convert("RGB");im.thumbnail((tilew-6,tileh-6))
                sheet.paste(im,(col*tilew+(tilew-im.width)//2,y+20+(tileh-im.height)//2))
    out=X/"artifacts/previews"/f"{case}_comparison.png";out.parent.mkdir(parents=True,exist_ok=True)
    sheet.save(out,optimize=True);print(out,out.stat().st_size,flush=True)

