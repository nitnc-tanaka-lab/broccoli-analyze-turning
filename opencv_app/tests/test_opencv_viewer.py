"""OpenCVビューアの操作状態とデータ保持をGUIなしで検証する。"""

from pathlib import Path
import tempfile
import unittest

import cv2
import numpy as np

from src.research_broccoli.opencv_viewer import Viewer, find_font


class ViewerTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        folder = Path(self.temp.name)
        self.csv = folder / "test.csv"
        self.csv.write_bytes((
            "計測\nDATA No,DATE,TIME,軸1 帰還ﾄﾙｸﾓﾆﾀ,軸2 帰還ﾄﾙｸﾓﾆﾀ,軸9 帰還ﾄﾙｸﾓﾆﾀ,軸10 帰還ﾄﾙｸﾓﾆﾀ\n"
            "0,2026/07/16,13:00:00,1,2,-3,4\n"
            "2,2026/07/16,13:00:01,5,6,-7,8\n"
            "1,2026/07/16,13:00:01,9,10,-11,12\n"
        ).encode("cp932"))
        # 状態テストはフォントを必要としない。描画テスト時のみ実在フォントを探す。
        self.viewer = Viewer([self.csv], Path("unused.ttf"))

    def test_play_seek_end_and_restart(self):
        v = self.viewer
        v.toggle_play()
        self.assertTrue(v.playing)
        self.assertTrue(v.advance(v.tick+1))
        self.assertEqual(v.position, 1)
        self.assertEqual(v.rows.iloc[1]["データ番号"], 1)
        v.advance(v.tick+1)
        self.assertEqual(v.position, 2)
        self.assertFalse(v.playing)
        v.toggle_play()
        self.assertEqual(v.position, 0)
        v.seek(1)
        self.assertFalse(v.playing)

    def test_time_range_duplicates_zoom_and_axis_selection(self):
        v = self.viewer
        v.set_range(1, 1)
        self.assertEqual(len(v.filtered), 2)
        self.assertEqual(len(v.rows), 2)
        stats = v.stats.copy()
        v.zoom(.5)
        v.action("axis_9")
        self.assertNotIn(9, v.visible)
        self.assertTrue(stats.equals(v.stats))
        self.assertEqual(len(v.data), 3)
        v.set_range(2, 0)
        self.assertEqual(len(v.filtered), 3)

    def test_boundary_edit_invalid_value_does_not_change_limits(self):
        v = self.viewer
        initial = v.boundaries.copy()
        v.action("limit_0")
        v.edit_text = "99999"
        v.key(13)
        self.assertEqual(v.boundaries, initial)
        self.assertTrue(v.message)
        v.key(27)
        v.action("limit_0")
        v.edit_text = "0"
        v.key(13)
        self.assertEqual(v.boundaries[0], 0)
        v.action("reset_limits")
        self.assertEqual(v.boundaries, initial)

    def test_render_and_mouse_hit_boxes(self):
        v = self.viewer
        try:
            v.font = str(find_font())
        except ValueError:
            self.skipTest("日本語フォントがインストールされていません")
        image = v.render()
        self.assertEqual(image.shape, (900, 1280, 3))
        self.assertEqual(image.dtype, np.uint8)
        v.mouse(cv2.EVENT_LBUTTONDOWN, 20, 115, 0)
        self.assertTrue(v.playing)
        v.seek(1)
        v.render()
        self.assertIsNotNone(v.graph_cache)

    def test_one_row_range_clamps_slider_values(self):
        v = self.viewer
        v.data = v.data.iloc[:1].copy()
        v.set_range(1, 1)
        self.assertEqual(len(v.filtered), 1)
        v.toggle_play()
        self.assertFalse(v.playing)


if __name__ == "__main__":
    unittest.main()
