from common import *
P15=X/"artifacts/p1_5"
R15=X/"reports/p1_5_runs"
L15=X/"logs/p1_5"
C15=X/"configs/p1_5"
LORA=D/"models/MiniMax-H3-Turbo/minimax_h3_ref2v_turbo_8step_v1.1_768p_bf16.safetensors"
BASE=D/"models/MiniMax-H3-ref2va"
EXPECTED_SHA="46c64fc94509489f18dd1f545172e30c8df7d4cc50a30e96744409b4288c937d"
STEPS=8;SEED=42;ALPHA=8;RANK=128
def jobs15():
    for case in CASES:
        for keep in (0,2):
            yield {"type":"turbo8","case":case,"keep":keep,"id":f"turbo8__{case}__keep{keep}"}
def prepare_dirs():
    for p in (P15,R15,L15,C15):p.mkdir(parents=True,exist_ok=True)
def available_runs15():
    return [r for j in jobs15() if (p:=R15/(j["id"]+".json")).exists() and (r:=read(p))["status"]=="PASS" and r.get("worker",{}).get("video")]

