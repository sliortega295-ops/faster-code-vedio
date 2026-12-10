#!/usr/bin/env python3
"""Exact minimum sampling-budget certificate for overlapping event intervals.

For source endpoints t_0 < ... < t_K, let p_i be computational bin boundaries.
Every local sampling bound and event quota is a forward difference constraint:
  p_{i+1}-p_i >= lower_i, p_{end}-p_{start} >= event.min_samples.
The longest path in this DAG is an exact lower bound on total render samples;
its distance labels themselves attain the bound and satisfy all constraints.
This is source-level feasibility, not a guarantee of renderer fidelity.
"""
from dataclasses import dataclass
from fractions import Fraction
import heapq
import math

from event_clock import Event, Clock


@dataclass(frozen=True)
class BudgetCertificate:
    source_edges: tuple[int, ...]
    lower: tuple[int, ...]
    # Exact constraints: endpoint indices and minimum distance
    edges: tuple[tuple[int,int,int,str], ...]
    min_prefix: tuple[int, ...]
    # One critical path providing a matching lower-bound witness
    critical_path: tuple[tuple[int,int,int,str], ...]

    @property
    def minimum(self):
        return self.min_prefix[-1]


def certify(source_frames, events, rate_floor=Fraction(4,5)):
    if source_frames<=0 or not 0<rate_floor<=1:
        raise ValueError("bad_source_clock")
    seen=set()
    for e in events:
        if e.id in seen or not 0<=e.start<e.end<=source_frames or e.min_samples<1:
            raise ValueError("invalid_event")
        seen.add(e.id)
    endpoints=tuple(sorted({0,source_frames,*[x for e in events for x in (e.start,e.end)]}))
    lookup={t:i for i,t in enumerate(endpoints)}
    lower=tuple(max(1,math.ceil((b-a)*rate_floor)) for a,b in zip(endpoints,endpoints[1:]))
    edges=[(i,i+1,n,"rate_floor") for i,n in enumerate(lower)]
    edges.extend((lookup[e.start],lookup[e.end],e.min_samples,"event:"+e.id) for e in events)
    edges=tuple(sorted(edges,key=lambda x:(x[1],x[0],x[3])))
    dist=[0]*len(endpoints)
    prev=[None]*len(endpoints)
    for i,j,w,label in edges:
        # edges ordered by destination; predecessors finalized earlier
        if prev[j] is None or dist[i]+w>dist[j]:
            dist[j]=dist[i]+w;prev[j]=(i,j,w,label)
    assert all(dist[j]-dist[i]>=w for i,j,w,_ in edges)
    critical=[];k=len(endpoints)-1
    while k:
        edge=prev[k];assert edge is not None
        critical.append(edge);k=edge[0]
    critical.reverse()
    assert sum(e[2] for e in critical)==dist[-1]
    return BudgetCertificate(endpoints,lower,edges,tuple(dist),tuple(critical))


def schedule(certificate, events, render_frames):
    """Allocate a feasible fixed budget without target-video scoring.

    Start at minimum-budget certificate, distribute surplus by convex
    marginal distortion, then perform feasible improving one-bin exchanges.
    Exact optimality claimed ONLY for the minimum achievable budget;
    the smooth fixed-budget schedule is a deterministic local optimum.
    """
    c=certificate
    if render_frames<c.minimum:raise ValueError("infeasible_event_budget")
    lengths=[j-i for i,j in zip(c.source_edges,c.source_edges[1:])]
    counts=[j-i for i,j in zip(c.min_prefix,c.min_prefix[1:])]
    def marginal_up(k):
        return Fraction(2*(counts[k]-lengths[k])+1,lengths[k])
    def marginal_down(k):
        return Fraction(-2*(counts[k]-lengths[k])+1,lengths[k])
    q=[(marginal_up(i),i) for i in range(len(lengths))]
    heapq.heapify(q)
    for _ in range(render_frames-c.minimum):
        _,k=heapq.heappop(q);counts[k]+=1;heapq.heappush(q,(marginal_up(k),k))
    while True:
        prefix=[0]
        for n in counts:prefix.append(prefix[-1]+n)
        best=None
        for donor,n in enumerate(counts):
            if n<=c.lower[donor]:continue
            for recv in range(len(counts)):
                if recv==donor:continue
                delta=marginal_down(donor)+marginal_up(recv)
                if delta>=0:continue
                # An event spanning donor but not receiver loses one sample.
                if any(i<=donor<j and not i<=recv<j and prefix[j]-prefix[i]<=w for i,j,w,_ in c.edges):continue
                cand=(delta,donor,recv)
                if best is None or cand<best:best=cand
        if best is None:break
        _,donor,recv=best;counts[donor]-=1;counts[recv]+=1
    prefix=[0]
    for n in counts:prefix.append(prefix[-1]+n)
    assert prefix[-1]==render_frames
    assert all(prefix[j]-prefix[i]>=w for i,j,w,_ in c.edges)
    lookup={t:i for i,t in enumerate(c.source_edges)}
    windows=tuple((e.id,prefix[lookup[e.start]],prefix[lookup[e.end]]) for e in events)
    clock=Clock(c.source_edges,tuple(prefix),windows)
    clock.audit(events)
    return clock
