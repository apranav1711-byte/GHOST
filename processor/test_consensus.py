import unittest
import numpy as np
from consensus import DepthConsensus


class DepthTests(unittest.TestCase):
    def setUp(self):
        view = dict(center=[0,0,0],ray=np.eye(3),projection=np.eye(3,4))
        self.model=DepthConsensus([view]*3,(4,3))

    def refine(self, values):
        layers = [np.full((3,4,3),[0,v>>8,v&255],np.uint8) for v in values]
        result = self.model.refine(layers)
        return [int(layer[0,0,1])*256+int(layer[0,0,2]) for layer in result]

    def test_compatible_surfaces_converge(self):
        result=self.refine([4096,4120,4120])
        self.assertTrue(4096<result[0]<4120)
        self.assertLess(max(result)-min(result),5)

    def test_occlusion_and_missing_depth(self):
        self.assertEqual(self.refine([4096,8000,0]),[4096,8000,0])

    def test_no_overlap(self):
        shifted = dict(center=[10,0,0],ray=np.eye(3),projection=np.column_stack((np.eye(3),[-10,0,0])))
        reference = dict(center=[0,0,0],ray=np.eye(3),projection=np.eye(3,4))
        self.model=DepthConsensus([reference,shifted,shifted],(4,3))
        self.assertEqual(self.refine([4096,4120,4120]),[4096,4120,4120])
