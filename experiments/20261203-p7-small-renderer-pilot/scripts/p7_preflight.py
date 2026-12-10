"""CPU preflight of unmodified official loading APIs, input decode, and hashes."""
from common import *
import sys,inspect,importlib.metadata
from p7_worker import set_imports,frames,NEGATIVE
def main(fam):
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    t=time.perf_counter();r={"family":fam,"status":"FAIL","at":now()}
    try:
        set_imports(fam)
        import torch,diffusers,transformers
        from PIL import Image
        if fam=="fun":
            from videox_fun.models import AutoencoderKLWan,CLIPModel,WanT5EncoderModel,WanTransformer3DModel
            from videox_fun.pipeline import WanFunControlPipeline
            from videox_fun.utils.utils import get_video_to_video_latent
            from omegaconf import OmegaConf
            j=next(j for j in read(X/"configs/render_jobs.json") if j["smoke"] and j["method"]=="fun_depth")
            a,*_=get_video_to_video_latent(j["depth"]["path"],81,[480,832],fps=16)
            assert a.shape==(1,3,81,480,832) and a.min()>=0 and a.max()<=1
            cls=WanFunControlPipeline
        else:
            from diffusers import AutoencoderKLWan,WanVACEPipeline,WanVideoToVideoPipeline
            cls=WanVACEPipeline if fam=="vace" else WanVideoToVideoPipeline
            j=next(j for j in read(X/"configs/render_jobs.json") if j["smoke"] and j["method"]==("vace_depth" if fam=="vace" else "sdedit"))
            a=frames(j["depth"] if fam=="vace" else j["proxy"],resample=fam=="sdedit")
            assert a.shape==(81,480,832,3)
        assert not torch.cuda.is_initialized()
        r.update(status="PASS",versions={"torch":torch.__version__,"diffusers":diffusers.__version__,"transformers":transformers.__version__},call_signature=str(inspect.signature(cls.__call__)),input_shape=list(a.shape))
    except Exception as e:r["error"]=err(e);print(r["error"]["traceback"])
    r["seconds"]=time.perf_counter()-t;write(X/"reports"/("preflight_"+fam+".json"),r)
    print(fam,r["status"],flush=True)
    return int(r["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main(sys.argv[1]))
