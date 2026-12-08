"""データ番号、色境界、再生データの整合性の確認。"""

import unittest

import pandas as pd

from src.research_broccoli.motor_animation import (
    default_boundaries, playback_rows,
)
from src.research_broccoli.motor_data import (
    DATA_NUMBER, MOTORS, SOURCE_ROW, TIMESTAMP, filter_time_range, load_motor_csv,
)


class AnimationTest(unittest.TestCase):
    def sample(self):
        header = "DATA No,DATE,TIME," + ",".join(f"軸{axis} 帰還ﾄﾙｸﾓﾆﾀ" for axis in MOTORS)
        csv = ("計測タイトル\n" + header + "\n"
               "2,2026/07/16,13:44:00,-10,20,30,40\n"
               "0,2026/07/16,13:43:59,0,0,0,0\n"
               "1,2026/07/16,13:44:00,-1,2,3,4\n")
        return load_motor_csv(csv.encode("cp932"))[0]

    def test_order_and_time_filter_preserve_data_numbers(self):
        data = self.sample()
        self.assertEqual(data[DATA_NUMBER].tolist(), [0, 2, 1])
        stamp = pd.Timestamp("2026-07-16 13:44:00")
        rows, valid = playback_rows(filter_time_range(data, stamp, stamp))
        self.assertTrue(valid)
        self.assertEqual(rows[DATA_NUMBER].tolist(), [1, 2])
        self.assertEqual(rows[SOURCE_ROW].tolist(), [3, 1])

    def test_fallback_for_invalid_or_duplicate_number(self):
        data = self.sample()
        for values in ([1, 1, 2], [None, 1, 2], [float("inf"), 1, 2]):
            data[DATA_NUMBER] = values
            rows, valid = playback_rows(data)
            self.assertFalse(valid)
            self.assertEqual(rows[SOURCE_ROW].tolist(), [1, 2, 3])

    def test_quantiles_include_all_axes_and_handle_missing_values(self):
        data = self.sample()
        for actual, expected in zip(default_boundaries(data), [0.0, 1.4, 3.6, 18.0]):
            self.assertAlmostEqual(actual, expected)
        data[list(MOTORS.values())] = float("nan")
        self.assertEqual(default_boundaries(data), [0.0] * 4)




if __name__ == "__main__":
    unittest.main()
