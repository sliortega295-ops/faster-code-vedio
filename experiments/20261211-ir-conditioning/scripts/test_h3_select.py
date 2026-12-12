import os,inspect,hashlib,json,pathlib,types
assert os.environ['CUDA_VISIBLE_DEVICES']==''
import torch, diffusers, cvm.video as cv
import diffusers.modular_pipelines.minimax_h3.before_denoise as h3
from diffusers.modular_pipelines.minimax_h3.modular_pipeline import audio_latent_num_frames,video_latent_num_frames
from h3_select import select_video_rows
root=pathlib.Path(__file__).resolve().parents[1]
model=os.environ.get('H3_ROOT')
p=tuple(json.loads((pathlib.Path(model)/'transformer_ref/config.json').read_text())['patch_size']) if model else (1,2,2)
assert p==(1,2,2) and video_latent_num_frames(124,17,5)==37
widths=(list(h3._ROPE_FRAMES_PER_LATENT)*8)[:37]
assert sum(widths)==124 and widths[:5]==[1,4,4,4,4]
sha=lambda f:hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()
r=dict(scope='CPU metadata and H3 packed input checks only; synthetic latent values and text. No DiT inference.',torch=str(torch.__version__),diffusers=str(diffusers.__version__),before_denoise_sha256=sha(h3.__file__),cvm_video_sha256=sha(cv.__file__),patch_size=p,temporal_nominal_bin_widths=widths,reference_grid=[37,17,30],row_order='t,y,x',tests=[])
torch.set_num_threads(2)
ar=torch.arange
def times(c):
    l=c.layout
    vals,inds=h3.MiniMaxH3SetTimestepsStep.build_row_timesteps(l['video_indices'],l['audio_indices'],c.rows.shape[0],0,l['text_indices'].numel(),.5,.35,.83,1.)
    return vals.reshape(-1)[inds.reshape(-1).long()]
for image in [False,True]:
    refs=[types.SimpleNamespace(kind='video',has_audio=False)]
    latents=[ar(37*34*60).float().reshape(1,1,37,34,60).expand(1,24,-1,-1,-1)]
    vr=h3.patchify_video_latents(latents[0],p)
    assert torch.equal(vr[:,0],latents[0][0,0,:,::2,::2].reshape(-1))
    if image:
        refs.insert(0,types.SimpleNamespace(kind='image'))
        latents.insert(0,torch.ones(1,24,1,48,64))
    tags=torch.tensor([1,1,0,0,1,0,0,1])
    lp=h3.MiniMaxH3Ref2VAPrepareLayoutStep.build_ref2va_packed_sequence(tags,refs,latents,[],37,34,60,audio_latent_num_frames(124),p,2,2,0)
    nv=lp[5]
    assert nv==18870+image*768 and lp[6]==0
    c=cv.Condition(torch.zeros(8,4),dict(zip(('position_ids','token_tags','video_indices','audio_indices','text_indices'),lp[:5])),torch.cat([h3.patchify_video_latents(l,p) for l in latents]))
    for k in (18870,9435,4718,1):
        idx=torch.linspace(0,18869,k).round().long()
        z=select_video_rows(c,idx)
        if k==18870:assert c is z
        a,b=c.layout,z.layout
        v=nv-18870
        assert torch.equal(z.rows[:v],c.rows[:v]) and torch.equal(z.rows[v:],c.rows[v:][idx])
        assert z.embeds is c.embeds
        original=torch.ones(len(a['token_tags']),dtype=torch.bool)
        original[a['video_indices'][v:nv]]=False
        original[a['video_indices'][v+idx]]=True
        for name in ['position_ids','token_tags']:assert torch.equal(a[name][original],b[name])
        assert torch.equal(times(c)[original],times(z))
        assert torch.equal(torch.cat([b[key+'_indices'] for key in ('text','audio','video')]).sort().values,ar(len(b['token_tags'])))
        for tag in ['video_indices','audio_indices','text_indices']:
            src=a[tag][original[a[tag]]]
            assert torch.equal(a['position_ids'][src],b['position_ids'][b[tag]])
        r['tests'].append(dict(style_image=bool(image),preserved_image_rows=v,retained_rows=k,dense_length=len(a['token_tags']),selected_length=len(b['token_tags']),ok=True))
    for bad in [[],[-1],[18870],[1,1],[2,1],[1.5],[True]]:
        try:select_video_rows(c,bad)
        except ValueError:pass
        else:raise AssertionError(bad)
r.update(status='PASS',negative_tests=14)
r['model_config_source']='checkpoint' if model else 'pinned test fixture'
if os.environ.get('TEST_OUT'): pathlib.Path(os.environ['TEST_OUT']).write_text(json.dumps(r,indent=2)+'\n')
print('PASS',len(r['tests']),'positive and',r['negative_tests'],'negative')
