import math
import unittest
from array import array
from PySide6.QtGui import QVector3D, QVector4D
from neurofocus.cosmos_scene import DUST_COUNTS, ENV_COUNTS, STRIDE, Orbit, sample_volume


class CameraTests(unittest.TestCase):
    def test_aim_and_screen_axes_after_orbit(self):
        c = Orbit()
        c.rotate(281,-90)
        radial,right,up = c.basis()
        for a,b in ((radial,right),(radial,up),(right,up)):
            self.assertAlmostEqual(QVector3D.dotProduct(a,b),0.,places=5)
        c.pan(40,-90,500)
        self.assertGreater(c.target.length(),1.)
        center = c.matrix(1200,500)*QVector4D(c.target,1)
        self.assertAlmostEqual(center.x()/center.w(),0.,places=5)
        self.assertAlmostEqual(center.y()/center.w(),0.,places=5)

    def test_input_bounds(self):
        c = Orbit()
        c.rotate(0,100000)
        self.assertLess(c.pitch,math.pi/2)
        for _ in range(30): c.zoom(12,True)
        self.assertEqual(c.distance,1.35)
        for _ in range(30): c.zoom(-12)
        self.assertEqual(c.distance,160.)

    def test_deterministic_volume_has_independent_disk_thickness(self):
        data = sample_volume(300)
        self.assertEqual(data,sample_volume(300))
        points = array("f")
        points.frombytes(data)
        self.assertEqual(len(points),(ENV_COUNTS[-1]+300+DUST_COUNTS[-1])*STRIDE)
        offset = ENV_COUNTS[-1]*STRIDE
        positions = points[offset:offset+300*STRIDE]
        self.assertLess(min(positions[1::STRIDE]),-.55)
        self.assertGreater(max(positions[1::STRIDE]),.55)
        self.assertTrue(all(math.isfinite(v) for v in points))
