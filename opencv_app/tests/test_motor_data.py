"""符号、欠損、重複日時を含む解析処理の確認。"""

import unittest

import pandas as pd

from src.research_broccoli.motor_data import (
    MOTORS, TIMESTAMP, filter_time_range, load_motor_csv, motor_statistics,
)


def csv_bytes(rows: str, encoding: str = "cp932") -> bytes:
    header = "DATE,TIME," + ",".join(f"軸{axis} 帰還ﾄﾙｸﾓﾆﾀ" for axis in MOTORS)
    return ("計測タイトル\n" + header + "\n" + rows).encode(encoding)


class MotorDataTest(unittest.TestCase):
    def test_signed_statistics_and_duplicate_seconds(self):
        data, messages = load_motor_csv(csv_bytes(
            "2026/07/16,13:44:00,-8,2,3,4\n"
            "2026/07/16,13:43:59,-2,4,5,6\n"
            "2026/07/16,13:44:00,1,6,7,8\n"
        ))
        self.assertFalse(messages)
        self.assertEqual(len(data), 3)
        self.assertEqual(data[MOTORS[9]].tolist(), [-2, -8, 1])
        stats = motor_statistics(data).loc[MOTORS[9]]
        self.assertEqual(stats["最大値"], 1)
        self.assertEqual(stats["最小値"], -8)
        self.assertEqual(stats["平均値"], -3)
        self.assertEqual(stats["最大絶対値"], 8)
        point = pd.Timestamp("2026-07-16 13:44:00")
        self.assertEqual(len(filter_time_range(data, point, point)), 2)

    def test_invalid_values_are_reported(self):
        data, messages = load_motor_csv(csv_bytes(
            "bad,13:44:00,1,2,3,4\n2026/07/16,13:44:00,bad,-5,3,4\n",
            "utf-8-sig",
        ))
        self.assertEqual(len(data), 1)
        self.assertEqual(len(messages), 2)
        self.assertTrue(pd.isna(data[MOTORS[9]].iloc[0]))
        self.assertEqual(motor_statistics(data).loc[MOTORS[10], "最大絶対値"], 5)

    def test_missing_columns_and_invalid_dates(self):
        with self.assertRaisesRegex(ValueError, "必要な列"):
            load_motor_csv(b"title\nDATE,TIME\n2026/07/16,13:44:00\n")
        with self.assertRaisesRegex(ValueError, "日時データ"):
            load_motor_csv(csv_bytes("bad,bad,1,2,3,4\n"))


if __name__ == "__main__":
    unittest.main()
