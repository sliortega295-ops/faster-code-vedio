from common import *
from cvm import WIDTH,HEIGHT,FPS,FRAMES,check_video
from inference.render import render
import shutil
for case,label in CASES.items():
    scene=X/"artifacts/scenes"/case
    scene.mkdir(parents=True,exist_ok=True)
    receipt=X/"reports"/f"rerender_{case}.json"
    if receipt.exists() and read(receipt).get("status")=="PASS": continue
    r={"case":case,"label":label,"official":probe(DATA/"Cases"/case/"code_video.mp4"),"scene":str(scene)}
    started=time.perf_counter()
    try:
        if not (scene/"case").exists():
            shutil.copytree(DATA/"Programs"/case,scene/"case")
        if not (scene/"vendor").exists():
            shutil.copytree(DATA/"Programs/shared",scene/"vendor")
        if not (scene/"shared").exists():
            (scene/"shared").symlink_to("vendor",target_is_directory=True)
        source_files=[p for p in (DATA/"Programs"/case).rglob("*") if p.is_file()]
        assert all(sha(f)==sha(scene/"case"/f.relative_to(DATA/"Programs"/case)) for f in source_files)
        write(scene/"settings.json",dict(width=WIDTH,height=HEIGHT,fps=FPS,frames=FRAMES))
        start=time.perf_counter()
        print("render start",case,flush=True)
        render(scene,"video")
        r["render_seconds"]=time.perf_counter()-start
        path=scene/"case/reconstruction.mp4"
        check_video(path)
        r["rerender"]=probe(path)
        r["check_video"]="PASS"; r["status"]="PASS"
        r["camera_trajectory"]=str(scene/"case/camera_trajectory.json")
        print("render PASS",case,r["render_seconds"],flush=True)
    except Exception as e:
        r["status"]="FAIL";r["check_video"]="NOT_PASSED";r["error"]=record_error(e)
        print(r["error"]["traceback"],flush=True)
    finally:
        r["total_seconds"]=time.perf_counter()-started
        write(receipt,r)

