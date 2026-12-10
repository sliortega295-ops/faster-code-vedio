from common import *
from cvm import check_video
from gpu_supervisor import jobs

def frame_hashes(path,vf=None):
    cmd=[str(D/"tools/bin/ffmpeg"),"-v","error","-nostdin","-threads","2","-i",str(path),"-map","0:v:0"]
    if vf:cmd+=["-vf",vf]
    cmd+=["-an","-pix_fmt","yuv420p","-f","framemd5","-"]
    text=subprocess.check_output(cmd,text=True)
    return [line.split(",")[-1].strip() for line in text.splitlines() if line.strip() and not line.startswith("#")]
r={"at":now(),"videos":[],"staged_sources":[],"h3_adaptations":[]}
for case in CASES:
    sr=read(X/"reports"/f"rerender_{case}.json")
    assert sr["status"]=="PASS"
    raw=Path(sr["rerender"]["path"])
    check_video(raw)
    v=probe(raw)
    assert v["sha256"]==sr["rerender"]["sha256"]
    r["videos"].append({"case":case,"type":"rerender","status":"PASS","video":v})
    scene=Path(sr["scene"])
    for src,dest in [(DATA/"Programs"/case,scene/"case"),(DATA/"Programs/shared",scene/"vendor")]:
        fs=[p for p in src.rglob("*") if p.is_file()]
        good=[sha(a)==sha(dest/a.relative_to(src)) for a in fs]
        assert all(good)
        r["staged_sources"].append({"case":case,"source":str(src),"staged":str(dest),"files":len(good),"all_sha256_equal":all(good)})
    inp=read(X/"configs/case_inputs.json")[case]
    if inp["h3_adaptation"]!="none":
        official=Path(inp["official_proxy"]["path"]);padded=Path(inp["h3_proxy"]["path"])
        a=frame_hashes(official);b=frame_hashes(padded,"crop=960:540:0:2")
        r["h3_adaptations"].append({"case":case,"original_decoded_frames":len(a),"adapted_cropped_decoded_frames":len(b),
            "decoded_center_pixels_identical":a==b,"matching_frame_hashes":sum(x==y for x,y in zip(a,b)),
            "method":"FFmpeg yuv420p per-frame framemd5 of original vs crop=960:540:0:2 of padded video"})
        assert a==b,"Lossless padding interior pixel mismatch"
for j in jobs():
    receipt=read(X/"reports/runs"/(j["id"]+".json"))
    assert receipt["status"]=="PASS"
    w=receipt["worker"];path=Path(w["video"]["path"])
    if j["type"]=="h3": check_video(path,audio=True)
    v=probe(path)
    assert v["sha256"]==w["video"]["sha256"]
    if j["type"]=="edenlive":
        assert (v["width"],v["height"],v["frames"],v["fps"],v["video_codec"],v["pixel_format"],v["audio_streams"])==(1280,704,121,24.0,"h264","yuv420p",0)
        proxy_path=path.with_name(j["case"]+"_proxy.mp4")
        pv=probe(proxy_path)
        assert (pv["width"],pv["height"],pv["frames"],pv["fps"])==(1280,704,31,6.0)
        r["videos"].append({"case":j["case"],"type":"edenlive_condition_proxy","status":"PASS","video":pv})
    r["videos"].append({"case":j["case"],"type":j["type"],"job":j["id"],"status":"PASS","video":v})
r["status"]="PASS";write(X/"reports/artifact_audit.json",r)
print("artifact audit PASS",len(r["videos"]),"video files",r["h3_adaptations"],flush=True)

