"""The viewer's geometry helpers. Skipped when numpy is not installed."""

import unittest

try:
    import numpy as np
    from satellite_tracker.viewer import llh_to_scene, sphere_mesh
except ImportError:
    np = None


@unittest.skipIf(np is None, "pip install numpy")
class ViewerMeshTest(unittest.TestCase):
    def test_sphere_vertices_lie_on_the_sphere(self):
        v, idx = sphere_mesh(2.0, lats=6, lons=12)
        r = np.linalg.norm(v["position"], axis=1)
        self.assertTrue(np.allclose(r, 2.0, atol=1e-5))
        self.assertEqual(len(idx), 6 * 12 * 6)
        self.assertLess(idx.max(), len(v))

    def test_scene_position_axes(self):
        x, y, z = llh_to_scene(0, 90, 0)
        self.assertAlmostEqual(float(y), 6378.135, places=2)
        self.assertAlmostEqual(float(x), 0, places=2)
        self.assertAlmostEqual(float(llh_to_scene(90, 0, 100)[2]), 6478.135, places=2)


if __name__ == "__main__":
    unittest.main()
