"""Only terminate process identities launched by this stage.
PID birth ticks + UID and (when available) pidfd avoid signaling a reused PID.
"""
from dataclasses import dataclass,asdict
from pathlib import Path
import os,time,signal,subprocess
@dataclass(frozen=True)
class Identity:
    pid:int;start:int;uid:int;ppid:int;pgid:int;sid:int
    @property
    def key(self):return (self.pid,self.start,self.uid)
def ident(pid):
    try:
        p=Path("/proc")/str(pid);uid=p.stat().st_uid;s=(p/"stat").read_text()
        r=s[s.rindex(")")+2:].split()
        return Identity(int(pid),int(r[19]),uid,int(r[1]),int(r[2]),int(r[3]))
    except (OSError,ValueError,IndexError):return None
def table():
    uid=os.getuid();data={}
    with os.scandir("/proc") as it:
        for e in it:
            if not e.name.isdigit():continue
            try:
                if e.stat(follow_symlinks=False).st_uid!=uid:continue
            except OSError:continue
            z=ident(int(e.name))
            if z is not None:data[z.pid]=z
    return data
def safe_signal(z,sig):
    old=ident(z.pid)
    if old is None or old.key!=z.key or z.uid!=os.getuid():return False
    if hasattr(os,"pidfd_open") and hasattr(signal,"pidfd_send_signal"):
        try:
            fd=os.pidfd_open(z.pid)
        except ProcessLookupError:return False
        try:
            cur=ident(z.pid)
            if cur is None or cur.key!=z.key:return False
            signal.pidfd_send_signal(fd,sig);return True
        except ProcessLookupError:return False
        finally:os.close(fd)
    try:
        cur=ident(z.pid)
        if cur is None or cur.key!=z.key:return False
        os.kill(z.pid,sig);return True
    except ProcessLookupError:return False
class Owned:
    def __init__(self,proc,root=None):
        self.proc=proc;self.root=root or ident(proc.pid)
        if self.root is None:raise RuntimeError("child vanished before identity capture")
        self.session=self.root.pid
        assert self.root.uid==os.getuid() and self.root.sid==self.session and self.root.pgid==self.session
        self.known={self.root.key:self.root}
    def members(self,ps=None):
        ps=table() if ps is None else ps
        live={z.pid:z for z in ps.values() if z.key in self.known}
        # A live original session member proves the session ID was not reused.
        if any(z.sid==self.session for z in live.values()):
            live.update({z.pid:z for z in ps.values() if z.uid==self.root.uid and z.sid==self.session})
        # Descendants that create a new session are still owned, but not siblings.
        while True:
            extra={z.pid:z for z in ps.values() if z.uid==self.root.uid and z.ppid in live and z.pid not in live}
            if not extra:break
            live.update(extra)
        self.known.update({z.key:z for z in live.values()})
        return live
    def descriptions(self):
        return [asdict(z) for z in self.known.values()]
    def signal(self,sig):
        return [z.pid for z in self.members().values() if safe_signal(z,sig)]
    def stop(self,grace=1.5):
        self.signal(signal.SIGTERM)
        end=time.monotonic()+grace
        while time.monotonic()<end:
            if self.proc.poll() is not None and not self.members():return
            time.sleep(.10)
        # Never signal an unverified PID or use a device-wide reset.
        for _ in range(4):
            self.signal(signal.SIGKILL)
            try:self.proc.wait(timeout=.4)
            except subprocess.TimeoutExpired:pass
            if not self.members():return
            time.sleep(.2)
    def owns(self,pid,ps=None):
        return pid in self.members(ps)
def conflict(s,card,members):
    g=next(r for r in s["gpus"] if r["index"]==card)
    apps=[a for a in s["compute_apps"] if a["uuid"]==g["uuid"]]
    other=[a for a in apps if a["pid"] not in members]
    # An unaccounted nonzero device is treated conservatively, even if a
    # driver/process race temporarily hides the context in the app query.
    wrong=[a for a in s["compute_apps"] if a["pid"] in members and a["uuid"]!=g["uuid"]]
    # Only explicit foreign app identities (or a nonzero device with no
    # attributable process at all) are evidence to yield. GPU totals and app
    # allocations are sampled at different instants; our own CPU/GPU weight
    # movement can legitimately change the accounting between the commands.
    unexplained=not apps and (g["used_mib"]!=0 or g["util_pct"]!=0)
    return {"foreign_apps":other,"wrong_device_own":wrong,"unexplained_nonzero":bool(unexplained),"gpu":g} if other or wrong or unexplained else None

def classify_guard(c,streak=0):
    """Admission was strictly zero. Once we own a launch, NVML context registration
    can lag the first 1 MiB allocation. Explicit other-device/foreign PIDs always
    yield immediately; only process-less unexplained use is debounced."""
    if not c:return "CLEAR",0
    if c.get("foreign_apps") or c.get("wrong_device_own") or c.get("device_identity_changed"):
        return "YIELD_FOREIGN",0
    g=c["gpu"]
    if g["used_mib"]<=16 and g["util_pct"]==0:
        return "DRIVER_INIT_JITTER",0
    n=streak+1
    return ("YIELD_UNATTRIBUTED" if n>=3 else "CONFIRM_UNATTRIBUTED"),n
