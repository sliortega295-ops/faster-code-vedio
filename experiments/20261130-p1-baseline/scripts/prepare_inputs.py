from common import *
from cvm import WIDTH,HEIGHT,FPS,FRAMES,check_video
from PIL import Image
import shutil
records={}
for case,label in CASES.items():
    p=DATA/"Cases"/case
    raw=p/"code_video.mp4"
    r={"case":case,"label":label,"official_proxy":probe(raw),"official_check_video":None,
       "reference":{"path":str(p/"reference.png"),"sha256":sha(p/"reference.png")},
       "prompt":{"path":str(p/"prompt.txt"),"text":(p/"prompt.txt").read_text().strip(),"sha256":sha(p/"prompt.txt")}}
    with Image.open(p/"reference.png") as im:
        r["reference"]["size"]=list(im.size)
    try:
        check_video(raw)
        r["official_check_video"]="PASS"
        h3=raw
        r["h3_adaptation"]="none"
    except Exception as e:
        r["official_check_video"]="FAIL"
        r["official_check_error"]=str(e)
        v=r["official_proxy"]
        if (v["width"],v["height"],v["frames"],v["fps"],v["video_codec"],v["pixel_format"],v["audio_streams"])!=(960,540,124,24.0,"h264","yuv420p",0):
            raise
        h3=X/"artifacts/h3/inputs"/case/"code_video_padded.mp4"
        h3.parent.mkdir(parents=True,exist_ok=True)
        if not h3.exists():
            subprocess.run([str(D/"tools/bin/ffmpeg"),"-nostdin","-v","error","-n","-i",str(raw),"-vf","pad=960:544:0:2:color=black","-an","-c:v","libx264","-pix_fmt","yuv420p","-qp","0","-threads","4",str(h3)],check=True)
        r["h3_adaptation"]="Two black rows above and below (no resize/trim/drop), lossless H.264 re-encode; identical file for keep=0 and keep=5"
    check_video(h3)
    r["h3_proxy"]=probe(h3)
    r["h3_check_video"]="PASS"
    records[case]=r
    print(case,r["official_check_video"],r["h3_adaptation"],flush=True)
write(X/"configs/case_inputs.json",records)

