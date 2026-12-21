"""Deterministic numerical tests; run using GDAL-capable Python."""
import unittest
import numpy as np
from growth_replay import growth,sample,weights
class TestGrowth(unittest.TestCase):
    def test_no_change(self):
        a=np.full((31,31),.2);r=np.zeros_like(a)
        motion,cand,first=growth(a,r,0,0,15,3)
        np.testing.assert_allclose(motion,cand)
        np.testing.assert_allclose(first,.8)
    def test_nonnegative_and_no_invented_rain(self):
        a=np.zeros((31,31));r=np.full_like(a,5.)
        _,c,_=growth(a,r,0,0,15,1);np.testing.assert_allclose(c,0.)
        a[:]=.1;_,c,_=growth(a,-r,0,0,15,1);self.assertTrue(np.all(c>=0))
    def test_signed_growth(self):
        a=np.full((31,31),.2);r=np.full_like(a,.1)
        m,g,_=growth(a,r,0,0,15,1);_,d,_=growth(a,-r,0,0,15,1)
        self.assertTrue(np.all(g>m));self.assertTrue(np.all(d<m))
    def test_missing_never_zero(self):
        a=np.full((31,31),.2);r=np.full_like(a,np.nan)
        m,g,_=growth(a,r,0,0,15,1);self.assertTrue(np.isfinite(m).all());self.assertTrue(np.isnan(g).all())
        w=np.ones_like(a)/a.size;cov,vals=sample(w,[m,g]);self.assertEqual(cov,0);self.assertEqual(vals,[None,None])
    def test_area_coverage(self):
        shape=(3,3);geom={'type':'Polygon','coordinates':[[[0,3],[1,3],[1,2],[0,2],[0,3]]]}
        w=weights(geom,(0,1,0,3,0,-1),shape);self.assertAlmostEqual(w[0,0],1);self.assertAlmostEqual(w.sum(),1)
if __name__=='__main__':unittest.main()
