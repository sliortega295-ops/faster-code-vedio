"""Compatibility facade for the byte-identical P7 Eden worker.
P18's independent fresh NVML admission and parent ownership guard remain
authoritative, with GPU0/6 excluded. No CUDA before successful admission."""
from common import *
from p15_worker_admit import admit as strict_admit
_first={}
def admit(card,phase,already_admitted=False):
 p=strict_admit(card,allow_own=already_admitted,initial_proof=_first.get(card))
 if not already_admitted:_first[card]=p
 return p
