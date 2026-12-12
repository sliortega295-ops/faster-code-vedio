"""Select an ordered subset of reference VIDEO rows without modifying presentation tokens.
Assumes CVM.Condition containing [optional style image rows, single video rows] without reference audio.
Pass local row numbers (0-based time, y, x). No dense attention mask or positional renumbering.
"""
import torch
def select_video_rows(condition, keep, *, video_rows=18870):
    rows=condition.rows
    lay=condition.layout
    if set(lay)!={'position_ids','token_tags','video_indices','text_indices','audio_indices'}:
        raise ValueError("unknown layout")
    if rows.ndim!=2 or video_rows<=0 or rows.shape[0]<video_rows:
        raise ValueError("invalid reference length")
    keep=torch.as_tensor(keep,device=rows.device)
    if keep.ndim!=1 or keep.dtype not in (torch.int32,torch.int64) or not keep.numel():
        raise ValueError('supply ordered integer indices, use original base condition when dropping the reference')
    keep=keep.to(torch.long)
    if keep[0]<0 or keep[-1]>=video_rows or not torch.all(keep[1:]>keep[:-1]):
        raise ValueError('indices must be unique, sorted and in range')
    if keep.numel()==video_rows:return condition
    nv=rows.shape[0]
    video=lay['video_indices']
    n=lay['token_tags'].numel()
    if video.numel() <= nv or lay['position_ids'].shape[0]!=n:
        raise ValueError('incompatible target or packed geometry')
    nr=nv-video_rows
    # The optional image prefix survives in full, as do target audio, target video, and text/vision tokens.
    vi=torch.cat([torch.arange(nr,device=rows.device),keep+nr])
    active=torch.ones(n,dtype=torch.bool,device=rows.device)
    active[video[nr:nv]]=False
    active[video[vi]]=True
    mapping=active.long().cumsum(0)-1
    new={k:lay[k][active] for k in ('position_ids','token_tags')}
    for k in ('video_indices','audio_indices','text_indices'):
        inds=lay[k]
        new[k]=mapping[inds[active[inds]]]
    return type(condition)(condition.embeds,new,rows[vi])
