"""Device admission directly before the exact P6.5 vLLM entry point."""
from common import *
from p13_worker_admit import admit
import sys
def main():
    card=int(sys.argv[1]);assert sys.argv[2]=="serve"
    admit(card)
    os.execv(sys.executable,[sys.executable,str(X/"scripts/vllm_cli.py"),*sys.argv[2:]])
if __name__=="__main__":main()
