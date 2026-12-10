from p15_common import *
from safetensors import safe_open
from gpu_supervisor import snapshot
import collections
prepare_dirs()
p1=read(X/"reports/p1_summary.json")
assert p1["status"]=="PASS" and p1["completion_counts"]["eval_axes_passed"]==24
inputs=read(X/"configs/case_inputs.json")
for c,z in inputs.items():
    for role in ("official_proxy","h3_proxy","reference","prompt"):
        assert sha(z[role]["path"])==z[role]["sha256"],(c,role)
actual_sha=sha(LORA);assert actual_sha==EXPECTED_SHA,(actual_sha,EXPECTED_SHA)
targets={}
with safe_open(str(LORA),framework="pt",device="cpu") as f:
    md=f.metadata();assert int(md["alpha"])==ALPHA and md["key_format"]=="minimax-h3-diffusers"
    keys=set(f.keys())
    for k in sorted(keys):
        if not k.endswith(".lora_A.default.weight"):continue
        name=k.removesuffix(".lora_A.default.weight")
        b=name+".lora_B.default.weight";assert b in keys
        a_shape=list(f.get_slice(k).get_shape());b_shape=list(f.get_slice(b).get_shape())
        assert len(a_shape)==len(b_shape)==2 and a_shape[0]==b_shape[1]==RANK
        targets[name]={"A":a_shape,"B":b_shape,"base_shape":[b_shape[0],a_shape[1]]}
assert len(targets)==312 and len(keys)==624 and len(targets)*2==len(keys)
index_path=BASE/"transformer/diffusion_pytorch_model.safetensors.index.json"
idx=read(index_path)["weight_map"];shards=collections.defaultdict(list)
for k,rec in targets.items():
    w=k+".weight";assert w in idx,w
    shards[idx[w]].append((w,rec["base_shape"]))
for shard,items in shards.items():
    with safe_open(str(BASE/"transformer"/shard),framework="pt",device="cpu") as f:
        for k,expected in items:
            assert list(f.get_slice(k).get_shape())==expected,(k,expected)
repo_status={}
for repo in ("CodeVideoModel","EdenLive","MiniMax-H3"):
    p=D/"repos"/repo
    status=subprocess.check_output(["git","-C",str(p),"status","--porcelain","--untracked-files=all"],text=True,env={**os.environ,"GIT_OPTIONAL_LOCKS":"0"}).strip()
    assert not status,repo
    repo_status[repo]=subprocess.check_output(["git","-C",str(p),"rev-parse","HEAD"],text=True).strip()
rec={"status":"PASS","at":now(),"p1_summary_sha256":sha(X/"reports/p1_summary.json"),
     "p1_case_inputs_sha256":sha(X/"configs/case_inputs.json"),"checkpoint":str(LORA),"checkpoint_sha256":actual_sha,
     "metadata":md,"rank":RANK,"alpha":ALPHA,"runtime_lora_scale":1.0,"effective_scale":ALPHA/RANK,
     "target_module_count":len(targets),"tensor_count":len(keys),"base_shape_checks":len(targets),
     "targets":targets,"base":str(BASE),"nfe":8,"schedule_grid_points":9,"video_shift":12,"audio_shift":3,
     "reference_preprocess":"unchanged P1 CVM, fixed short edge 2048, output 960x544 124 frames 24fps; 768p release LoRA tested at benchmark workload, not native 768p",
     "sampler":"same CVM data-ward Euler, N=8 updates, LoRA attached to transformer_ref; P1 seeds/noise streams and early-only condition switch",
     "sources":{"checkpoint":"https://huggingface.co/lightx2v/Minimax-h3-Turbo/blob/main/minimax_h3_ref2v_turbo_8step_v1.1_768p_bf16.safetensors",
            "v1_1_release":"https://huggingface.co/lightx2v/Minimax-h3-Turbo/discussions/57",
            "ref2v_8step_precedent":"https://huggingface.co/lightx2v/Minimax-h3-Turbo/discussions/51",
            "loader":"https://github.com/ModelTC/Minimax-H3-Turbo/blob/main/inference_minimax_h3.py",
            "schedule_note":"v1.1 post explicitly limits shift=6 recommendation to FL2V, not REF2V. Ref2V 8-step v1.0 publisher precedent and base/CVM defaults use 12/3 Euler. Adopt same 12/3 for v1.1 P1.5, not claim an explicit new v1.1 shift release."},
     "decision_rule":{"label":"engineering operating-point selection for P2, not statistical generalization",
         "controlled_pairs":"8-step keep=2 vs 20-step keep=5 (25% each), plus keep=0 diagnostic",
         "max_allowed_controlled_loss":{"official_structure":5,"prompt_anchored_structure":5,"quality":10,"overall":5},
         "pure_guard":"No newly major/critical score cap in official or prompt-anchored Structure or Quality, and prompt-anchored loss <=10 points in each keep0 pair.",
         "controlled_guard":"No newly central major/critical cap on controlled Structure/Quality; inspect score flags, retained visual observations.",
         "efficiency":"At least 20% mean GPU-second reduction vs P1 20-step across matched pairs; elapsed times descriptive because P1 dual GPU vs P1.5 single GPU and concurrent I/O.",
         "recommendation":"Lock 8 only if both controlled pairs pass quality guards and no pure catastrophic regression, and efficiency guard passes. Otherwise return 20 for P2; if score review flags affect the decision, conservative return-20 and state why."},
     "source_repos":repo_status,"gpu_snapshot":snapshot()}
write(C15/"protocol.json",rec)
print("P1.5 preflight PASS",rec["checkpoint_sha256"],len(targets),"LoRA targets",len(keys),"tensors",flush=True)

