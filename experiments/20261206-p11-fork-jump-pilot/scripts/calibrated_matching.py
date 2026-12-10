"""Pure CPU identity assignment, fixed before new scores are observed."""
from itertools import product
from sensitivity import iou
def distinct_assignment(boxes,labels,max_iou=.5):
    opts=[sorted(boxes.get(k,[]),key=lambda q:-q["confidence"])[:6] for k in labels]
    if not all(opts):return None
    valid=[v for v in product(*opts) if all(iou(v[i]["box"],v[j]["box"])<=max_iou for i in range(len(v)) for j in range(i+1,len(v)))]
    if not valid:return None
    return dict(zip(labels,max(valid,key=lambda v:sum(x["confidence"] for x in v))))
def earliest_assignment(frames,labels,min_remaining=8):
    for k,boxes in enumerate(frames):
        if len(frames)-k<min_remaining:break
        a=distinct_assignment(boxes,labels)
        if a:return k,a
    return None,None
