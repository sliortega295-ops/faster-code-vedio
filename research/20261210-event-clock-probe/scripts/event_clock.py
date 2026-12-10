#!/usr/bin/env python3
"""Experimental integer clock allocator for disjoint typed event windows.

This is a CPU source-clock prototype, not a guarantee about a video model.
Primary contract: immutable world trajectory evaluated at monotonically warped
times, with the inverse sample map retained. Exact event membership is
preserved under frame-center nearest-neighbour sampling of the source trace;
pixels outside these intervals need not roundtrip exactly if compressed.
"""
from dataclasses import dataclass
from fractions import Fraction
import heapq
import math


@dataclass(frozen=True, order=True)
class Event:
    start: int
    end: int
    min_samples: int
    id: str


@dataclass(frozen=True)
class Segment:
    start: int
    end: int
    event: str | None
    minimum: int
    desired: int


@dataclass(frozen=True)
class Clock:
    source_edges: tuple[int, ...]
    render_edges: tuple[int, ...]
    event_render_windows: tuple[tuple[str, int, int], ...]

    def __post_init__(self):
        if (len(self.source_edges) != len(self.render_edges)
            or self.source_edges[0] != 0 or self.render_edges[0] != 0
            or any(b <= a for a,b in zip(self.source_edges,self.source_edges[1:]))
            or any(b <= a for a,b in zip(self.render_edges,self.render_edges[1:]))):
            raise ValueError("clock_must_be_strictly_monotone")

    @staticmethod
    def _map(value, src, dst):
        if value < src[0] or value > src[-1]:
            raise ValueError("out_of_range")
        for i,(l,r) in enumerate(zip(src,src[1:])):
            if value <= r:
                return dst[i]+Fraction(value-l,r-l)*(dst[i+1]-dst[i])
        raise AssertionError("unreachable")

    def to_render_time(self, value):
        return self._map(value,self.source_edges,self.render_edges)

    def to_source_time(self, value):
        return self._map(value,self.render_edges,self.source_edges)

    def source_times_for_render_frames(self):
        return [self.to_source_time(Fraction(2*i+1,2)) for i in range(self.render_edges[-1])]

    def render_indices_for_output_frames(self):
        return [int(self.to_render_time(Fraction(2*i+1,2))) for i in range(self.source_edges[-1])]

    def audit(self, events):
        source_times=self.source_times_for_render_frames()
        inverse=self.render_indices_for_output_frames()
        assert all(a<b for a,b in zip(source_times,source_times[1:]))
        out=[]
        for e in events:
            flags=[e.start<=v<e.end for v in source_times]
            restored=[flags[i] for i in inverse]
            original=[e.start<=i<e.end for i in range(self.source_edges[-1])]
            if restored!=original or sum(flags)<e.min_samples:
                raise ValueError("event_contract_not_satisfied")
            out.append(dict(event=e.id,original_frames=e.end-e.start,
                            render_frames=sum(flags),roundtrip_membership_exact=True))
        return out


def allocate(source_frames: int, render_frames: int, events: list[Event],
             *, non_event_min_ratio=Fraction(4,5)) -> Clock:
    """Minimize sum (n_i-L_i)^2/L_i subject to event minima and budget.

    Strictly disjoint event windows only in this proof of concept; explicitly
    reject overlap instead of pretending successful certification. The arbitrary
    non-event compression bound is an engineering parameter, not a calibrated
    neural channel limit. All times are integer source-frame bin edges.
    """
    if source_frames<=0 or render_frames<=0 or not 0<non_event_min_ratio<=1:
        raise ValueError("bad_budget")
    segments=[]
    cursor=0
    ids=set()
    for e in sorted(events):
        if e.id in ids or not 0<=e.start<e.end<=source_frames or e.min_samples<=0:
            raise ValueError("bad_event")
        if e.start<cursor:
            raise ValueError("overlap_unsupported")
        ids.add(e.id)
        if e.start>cursor:
            n=e.start-cursor
            segments.append(Segment(cursor,e.start,None,max(1,math.ceil(n*non_event_min_ratio)),n))
        n=e.end-e.start
        segments.append(Segment(e.start,e.end,e.id,e.min_samples,n))
        cursor=e.end
    if cursor<source_frames:
        n=source_frames-cursor
        segments.append(Segment(cursor,source_frames,None,max(1,math.ceil(n*non_event_min_ratio)),n))
    alloc=[s.minimum for s in segments]
    remain=render_frames-sum(alloc)
    if remain<0:
        raise ValueError("infeasible_event_budget")
    def marginal(j):
        s=segments[j]
        # Exact, separable convex cost. Greedy lowest incremental cost is optimal.
        return Fraction(2*(alloc[j]-s.desired)+1,s.end-s.start)
    queue=[(marginal(j),j) for j in range(len(segments))]
    heapq.heapify(queue)
    for _ in range(remain):
        _,j=heapq.heappop(queue);alloc[j]+=1;heapq.heappush(queue,(marginal(j),j))
    x=[0];y=[0];windows=[]
    for s,n in zip(segments,alloc):
        if s.event:
            windows.append((s.event,y[-1],y[-1]+n))
        x.append(s.end);y.append(y[-1]+n)
    c=Clock(tuple(x),tuple(y),tuple(windows))
    c.audit(events)
    return c
