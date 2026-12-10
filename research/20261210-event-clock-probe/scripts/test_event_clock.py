import unittest
from fractions import Fraction
from itertools import product
from event_clock import Event, allocate

class TestClock(unittest.TestCase):
    def test_short_event_exact(self):
        for s,d in product(range(60,64),(2,4,8)):
            e=Event(s,s+d,16,"contact")
            c=allocate(124,124,[e])
            self.assertEqual(c.source_edges[-1],124)
            self.assertEqual(c.render_edges[-1],124)
            a=c.audit([e])[0]
            self.assertEqual(a["render_frames"],16)
            self.assertTrue(a["roundtrip_membership_exact"])
    def test_two_events(self):
        es=[Event(22,26,12,"contact"),Event(72,76,12,"state")]
        c=allocate(124,124,es)
        self.assertEqual([r["render_frames"] for r in c.audit(es)],[12,12])
        for t in (Fraction(i,2) for i in range(249)):
            self.assertEqual(c.to_source_time(c.to_render_time(t)),t)
    def test_identity(self):
        c=allocate(124,124,[])
        self.assertEqual(c.source_edges,c.render_edges)
        self.assertEqual(c.render_indices_for_output_frames(),list(range(124)))
    def test_infeasible(self):
        with self.assertRaisesRegex(ValueError,"infeasible_event_budget"):
            allocate(124,124,[Event(60,62,80,"contact")])
    def test_overlap_explicit(self):
        with self.assertRaisesRegex(ValueError,"overlap_unsupported"):
            allocate(124,124,[Event(50,70,16,"event1"),Event(60,80,16,"event2")])
    def test_reduced_budget(self):
        e=Event(60,62,16,"contact")
        c=allocate(124,108,[e],non_event_min_ratio=Fraction(3,4))
        self.assertEqual(c.render_edges[-1],108)
        self.assertEqual(c.audit([e])[0]["render_frames"],16)

if __name__=="__main__":
    unittest.main(verbosity=2)
