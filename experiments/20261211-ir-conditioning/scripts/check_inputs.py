"""Check real, pre-generated proxy video and mask bytes without using an accelerator."""
from pathlib import Path
import json, hashlib, sys, shutil, subprocess
from fractions import Fraction
import numpy as np

root=Path(__file__).resolve().parents[1]
def read(path):
    return json.loads((root/path).read_bytes())
def sha(path):
    return hashlib.sha256((root/path).read_bytes()).hexdigest()
def check():
    if not __debug__:
        raise RuntimeError("Assertions required")
    cases=read('configs/cases.json')['cases']
    expected=read('reports/id_export.json')['items']
    widths=read('reports/layout.json')['temporal_nominal_bin_widths']
    assert len(widths)==37 and sum(widths)==124
    assert [c['case'] for c in cases]==[m['case'] for m in expected] and len(cases)==4
    probe=shutil.which('ffprobe')
    stats=[]
    for case,meta in zip(cases,expected):
        base=Path('artifacts')/case['case']
        assert read(base/'meta.json')==meta and meta['sha256']==sha(base/'id.npz')
        assert meta['id_hash_matches']==meta['pose_hash_matches']==124
        with np.load(root/base/'id.npz',allow_pickle=False) as src:
            ids=src['ids']
        assert ids.shape==(124,544,960) and ids.dtype==np.uint8
        hist=np.bincount(ids.reshape(-1),minlength=256)
        known={e['id'] for e in meta['entities']}
        present=set(np.flatnonzero(hist))-{0,255}
        assert present<=known and present
        assert len(case['arms'])==6
        for name,digest in case['arms'].items():
            path=root/base/(name+'.mp4')
            assert sha(path)==digest
            if probe:
                command=[probe,'-v','error','-show_entries','stream=width,height,nb_frames,avg_frame_rate,codec_name,pix_fmt','-of','json',str(path)]
                stream,=json.loads(subprocess.check_output(command))['streams']
                assert [stream[k] for k in ('width','height','nb_frames','codec_name','pix_fmt')]==[960,544,'124','h264','yuv420p']
                assert Fraction(stream['avg_frame_rate'])==24
        stats.append(dict(case=meta['case'],visible_ids=sorted(map(int,present)),n_declared=len(known),arms=len(case['arms'])))
    return dict(status='PASS',scope='CPU only',masks=len(stats),frames=sum(m['frames'] for m in expected),verified_mp4s=sum(s['arms'] for s in stats),ffprobe_headers=bool(probe),cases=stats)
if __name__=='__main__':
    print(json.dumps(check(),indent=2))
