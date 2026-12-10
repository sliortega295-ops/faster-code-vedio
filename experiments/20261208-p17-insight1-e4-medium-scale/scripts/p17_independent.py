import statistics as st
def mean(v):return st.mean(v) if v else None
def iou(a,b):
    area=lambda q:max(0,q[2]-q[0])*max(0,q[3]-q[1])
    ov=area([max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])]);return ov/max(1e-18,area(a)+area(b)-ov)

def independent(z,e):
    """Exactly P13's frozen spatial independent-box sensitivity, not primary score."""
    if not z:return {"score":None,"strict_pass":None}
    if e.get("spatial") is None:return {"score":z["score"],"strict_pass":z["strict_pass"],"applicable":False}
    a,b=e["object_1"],e["object_2"];h,w=z["shape"][1:3];fs=[]
    for x in z["frames"]:
        aa,bb=x["boxes"][a],x["boxes"][b];cand=[]
        for u in aa:
            au=u["box"]
            for v in bb:
                bv=v["box"];ov=iou(au,bv);dx=((au[0]+au[2])-(bv[0]+bv[2]))/(2*w);dy=((au[1]+au[3])-(bv[1]+bv[3]))/(2*h)
                rel=("left" if dx<0 else "right") if abs(dx)>abs(dy) else ("above" if dy<0 else "below")
                if rel==e["spatial"] and ov<.5:cand.append((.5*(1-ov)+.25*(u["confidence"]+v["confidence"]),ov))
        best=max(cand) if cand else None;fs.append((bool(best),.4+.6*(1-best[1]) if best else .4 if aa and bb else .2 if aa or bb else 0.))
    return {"score":mean([v for _,v in fs]),"strict_pass":sum(x for x,_ in fs)>=12,"independent_frames":sum(x for x,_ in fs),"applicable":True,"threshold":"IoU<0.5; frozen original relation formula"}
