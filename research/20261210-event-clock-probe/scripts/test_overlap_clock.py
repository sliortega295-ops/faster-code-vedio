import unittest
from fractions import Fraction
from itertools import product
import random
from event_clock import Event
from overlap_clock import certify,schedule

class TestOverlapBudget(unittest.TestCase):
    def test_shared_samples_overlap(self):
        es=[Event(60,64,16,"contact"),Event(62,66,16,"state")]
        c=certify(124,es)
        self.assertEqual(sum(x[2] for x in c.critical_path),c.minimum)
        # Overlapping events share native samples; do not sum quotas blindly.
        self.assertLess(c.minimum, 124-6+32)
        clock=schedule(c,es,124)
        self.assertTrue(all(x["roundtrip_membership_exact"] for x in clock.audit(es)))
    def test_exact_minimum(self):
        r=random.Random(42)
        for trial in range(40):
            n=5
            es=[Event(*sorted(r.sample(range(n+1),2)),r.randint(2,5),str(i)) for i in range(3)]
            c=certify(n,es,Fraction(1,2))
            # Small exhaustive integer comparison independent of our solver.
            observed=None
            for alloc in product(range(1,7),repeat=len(c.lower)):
                if any(a<b for a,b in zip(alloc,c.lower)):continue
                edge=[0]
                for v in alloc:edge.append(edge[-1]+v)
                if any(edge[j]-edge[i]<w for i,j,w,_ in c.edges):continue
                total=edge[-1]
                observed=total if observed is None else min(observed,total)
            self.assertEqual(observed,c.minimum,(trial,es,c))
            with self.assertRaisesRegex(ValueError,"infeasible_event_budget"):
                schedule(c,es,c.minimum-1)
            self.assertTrue(all(x["roundtrip_membership_exact"] for x in schedule(c,es,c.minimum).audit(es)))
    def test_nonuniform_reduced_budget(self):
        es=[Event(30,32,12,"one"),Event(31,34,10,"two"),Event(85,87,8,"three")]
        c=certify(124,es,Fraction(1,2))
        self.assertLess(c.minimum,124)
        a=schedule(c,es,c.minimum+8)
        self.assertEqual(a.render_edges[-1],c.minimum+8)
        self.assertTrue(all(x["roundtrip_membership_exact"] for x in a.audit(es)))
if __name__=="__main__":unittest.main(verbosity=2)
