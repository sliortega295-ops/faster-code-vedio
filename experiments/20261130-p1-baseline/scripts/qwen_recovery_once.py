from common import *
from eval_local import evaluate_axis
import argparse
p=argparse.ArgumentParser()
p.add_argument("--job",required=True);p.add_argument("--axis",required=True)
a=p.parse_args()
server=read(X/"reports/qwen_server.json")
assert server["status"]=="RUNNING" and server.get("ready_at")
pid=server["server_pid"]
proc=Path(f"/proc/{pid}")
cmd=proc.joinpath("cmdline").read_bytes().split(b"\0")
assert str(X/"scripts/vllm_cli.py").encode() in cmd and b"serve" in cmd
assert proc.joinpath("cwd").resolve()==X
# The ephemeral bearer is from this experiment's own verified process; never print/store it.
key=next(p.split(b"=",1)[1].decode() for p in proc.joinpath("environ").read_bytes().split(b"\0") if p.startswith(b"VLLM_API_KEY="))
run=read(X/"reports/runs"/f"{a.job}.json")
assert run["status"]=="PASS"
v=evaluate_axis(run,a.axis,f"http://127.0.0.1:{server['port']}",key)
raise SystemExit(v["status"]!="PASS")

