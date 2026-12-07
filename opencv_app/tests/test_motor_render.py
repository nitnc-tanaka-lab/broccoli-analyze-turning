"""OpenCV画像の色順、配置、境界値を確認する。"""

import unittest

import numpy as np

from src.research_broccoli.motor_render import (
    LOAD_COLORS, MISSING_COLOR, draw_motor_frame, load_color, validate_boundaries,
)


class MotorRenderTest(unittest.TestCase):
    def test_thresholds_signed_values_and_missing(self):
        boundaries = [10, 20, 30, 40]
        for value, level in [(0, 0), (10, 1), (-20, 2), (35, 3), (-40, 4)]:
            self.assertEqual(load_color(value, boundaries), LOAD_COLORS[level])
        for value in [None, float("nan"), float("inf")]:
            self.assertEqual(load_color(value, boundaries), MISSING_COLOR)
        self.assertEqual(load_color(0, [0, 0, 0, 0]), LOAD_COLORS[4])

    def test_invalid_boundaries(self):
        for limits in [[1, 2, 3], [1, 4, 3, 5], [-1, 2, 3, 4], [1, 2, 3, float("nan")]]:
            with self.assertRaises(ValueError):
                validate_boundaries(limits)

    def test_top_view_axis_placement_and_bgr_pixels(self):
        image = draw_motor_frame({10: 0, 9: -15, 2: -35, 1: 45}, [10, 20, 30, 40])
        self.assertEqual(image.shape, (460, 600, 3))
        self.assertEqual(image.dtype, np.uint8)
        for y, x, level in [(95, 85, 0), (95, 435, 1), (295, 85, 3), (295, 435, 4)]:
            np.testing.assert_array_equal(image[y, x], LOAD_COLORS[level])
        other = draw_motor_frame({}, [10, 20, 30, 40])
        np.testing.assert_array_equal(other[95, 85], MISSING_COLOR)
        np.testing.assert_array_equal(image[95, 85], LOAD_COLORS[0])


if __name__ == "__main__":
    unittest.main()
