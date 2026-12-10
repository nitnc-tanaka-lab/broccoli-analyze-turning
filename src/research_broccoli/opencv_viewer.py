"""OpenCVのウィンドウだけで操作するモータ負荷ログビューア。"""

import argparse
from functools import lru_cache
from pathlib import Path
import time

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

from .motor_animation import default_boundaries, playback_rows
from .motor_data import DATA_NUMBER, MOTORS, SOURCE_ROW, TIMESTAMP, filter_time_range, load_motor_csv, motor_statistics
from .motor_render import draw_motor_frame, validate_boundaries


WIDTH, HEIGHT = 1280, 900
WINDOW = "Broccoli motor load - OpenCV"
GRAPH = (500, 200, 1245, 515)
SERIES_COLORS = {9: (178, 114, 0), 10: (0, 159, 230), 1: (115, 158, 0), 2: (167, 121, 204)}


def find_font(path: str | None = None) -> Path:
    """WindowsとLinuxの日本語フォントを探す。明示指定も可能。"""
    if path:
        candidates = [Path(path)]
    else:
        candidates = [Path(p) for p in (
            "C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/YuGothM.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
        )]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise ValueError("日本語フォントが見つかりません。--font で日本語TTF/TTCを指定してください。")


@lru_cache(maxsize=12)
def font_at(path: str, size: int):
    return ImageFont.truetype(path, size)


class Viewer:
    """CSV・再生・時間範囲・操作状態。描画だけならGUIを起動しない。"""

    def __init__(self, files: list[Path], font: Path):
        self.files = files
        self.file_index = 0
        self.font = str(font)
        self.visible = set(MOTORS)
        self.speed_index = 1
        self.speeds = [1, 2, 5, 10, 20]
        self.playing = False
        self.position = 0
        self.tick = time.monotonic()
        self.editing = None
        self.edit_text = ""
        self.message = ""
        self.buttons = []
        self.drag_origin = None
        self.graph_cache = None
        self.load(0)

    def load(self, index: int) -> None:
        # 読めない次ファイルを選んでも、現在の解析データは保持する。
        data, messages = load_motor_csv(self.files[index].read_bytes())
        self.data, self.file_index = data, index
        self.initial_boundaries = default_boundaries(data)
        self.boundaries = self.initial_boundaries.copy()
        self.message = " ／ ".join(messages)
        self.set_range(0, len(data) - 1)

    def set_range(self, first: int, last: int) -> None:
        """両端の日時を含める。同一秒の行を範囲指定で分断しない。"""
        maximum = len(self.data) - 1
        first, last = sorted((max(0, min(first, maximum)), max(0, min(last, maximum))))
        self.range_start, self.range_end = first, last
        self.filtered = filter_time_range(self.data, self.data[TIMESTAMP].iloc[first], self.data[TIMESTAMP].iloc[last])
        self.rows, self.has_numbers = playback_rows(self.filtered)
        self.stats = motor_statistics(self.filtered)
        self.position, self.playing = 0, False
        self.reset_zoom()

    def reset_zoom(self) -> None:
        start = self.filtered[TIMESTAMP].iloc[0].value / 1e9
        end = self.filtered[TIMESTAMP].iloc[-1].value / 1e9
        self.view = (start - 0.5, end + 0.5) if start == end else (start, end)
        self.graph_cache = None

    def seek(self, position: int) -> None:
        self.position = max(0, min(int(position), len(self.rows) - 1))
        self.playing = False

    def toggle_play(self) -> None:
        if len(self.rows) < 2:
            return
        if not self.playing and self.position == len(self.rows) - 1:
            self.position = 0
        self.playing = not self.playing
        self.tick = time.monotonic()

    def advance(self, now: float) -> bool:
        """遅い端末でも行を飛ばさず、描画済みの次の行へ進める。"""
        if not self.playing or now - self.tick < 1 / self.speeds[self.speed_index]:
            return False
        self.position = min(self.position + 1, len(self.rows) - 1)
        self.tick = now
        if self.position == len(self.rows) - 1:
            self.playing = False
        return True

    def zoom(self, factor: float, fraction: float = 0.5) -> None:
        left, right = self.view
        center = left + (right - left) * fraction
        width = min(max((right - left) * factor, 0.01), max(1, (self.data[TIMESTAMP].iloc[-1] - self.data[TIMESTAMP].iloc[0]).total_seconds()) * 10)
        self.view = (center - width * fraction, center + width * (1 - fraction))
        self.graph_cache = None

    def _graph(self):
        """時系列の静止部分をキャッシュし、毎フレームの全行走査を避ける。"""
        if self.graph_cache is not None:
            return self.graph_cache.copy()
        graph = np.full((HEIGHT, WIDTH, 3), 248, np.uint8)
        x0, y0, x1, y1 = GRAPH
        left, right = self.view
        # pandasの日時精度に依存せず秒へ変換する。
        times = np.array([stamp.value / 1e9 for stamp in self.filtered[TIMESTAMP]])
        in_view = (times >= left) & (times <= right)
        values = self.filtered[list(MOTORS.values())].to_numpy(dtype=float)
        shown_columns = [list(MOTORS).index(axis) for axis in MOTORS if axis in self.visible]
        selected = values[in_view][:, shown_columns] if shown_columns else np.array([])
        valid = selected[np.isfinite(selected)]
        low, high = (float(valid.min()), float(valid.max())) if len(valid) else (-1.0, 1.0)
        padding = max((high - low) * 0.08, 1)
        low, high = low - padding, high + padding
        self.y_limits = low, high
        for step in range(5):
            y = round(y1 - (y1 - y0) * step / 4)
            cv2.line(graph, (x0, y), (x1, y), (220, 220, 220), 1)
            cv2.putText(graph, f"{low+(high-low)*step/4:.0f}", (425, y + 5), cv2.FONT_HERSHEY_SIMPLEX, .42, (60, 60, 60), 1)
        for axis, color in SERIES_COLORS.items():
            if axis not in self.visible:
                continue
            series = self.filtered[MOTORS[axis]].to_numpy(dtype=float)
            xs = np.rint((times - left) / (right - left) * (x1 - x0) + x0)
            # 欠損を跨いで線を引かず、1画素内の最小・最大を残して負荷ピークを保持する。
            good = in_view & np.isfinite(series)
            indices = np.flatnonzero(good)
            groups = np.split(indices, np.flatnonzero(np.diff(indices) > 1) + 1)
            for group in groups:
                if not len(group):
                    continue
                pixels = xs[group].astype(int)
                points = []
                starts = np.r_[0, np.flatnonzero(np.diff(pixels)) + 1, len(group)]
                for begin, end in zip(starts[:-1], starts[1:]):
                    chunk = group[begin:end]
                    chosen = sorted(set([int(chunk[0]), int(chunk[-1]), int(chunk[np.argmin(series[chunk])]), int(chunk[np.argmax(series[chunk])])]))
                    for k in chosen:
                        y = round(y1 - (series[k] - low) / (high - low) * (y1 - y0))
                        points.append((int(xs[k]), y))
                pts = np.array(points, np.int32)
                if len(pts) == 1:
                    cv2.circle(graph, tuple(pts[0]), 2, color, -1)
                else:
                    cv2.polylines(graph, [pts], False, color, 1, cv2.LINE_AA)
        cv2.rectangle(graph, (x0, y0), (x1, y1), (110, 110, 110), 1)
        self.graph_cache = graph.copy()
        return graph

    def render(self) -> np.ndarray:
        canvas = self._graph()
        texts = []
        def text(x, y, value, size=17, color=(35, 35, 35)):
            texts.append((x, y, str(value), size, color))
        self.buttons = []
        def button(x, y, w, label, action, active=False):
            rect = (x, y, x+w, y+34)
            cv2.rectangle(canvas, rect[:2], rect[2:], (195, 230, 210) if active else (230, 230, 230), -1)
            text(x+7, y+5, label, 16)
            self.buttons.append((rect, action))
        row = self.rows.iloc[self.position]
        text(15, 8, "収穫機のモータ負荷 — OpenCV", 25)
        text(15, 43, f"CSV {self.file_index+1}/{len(self.files)}：{self.files[self.file_index].name}", 16)
        text(15, 68, f"現在時刻：{row[TIMESTAMP]:%Y/%m/%d %H:%M:%S}  DATA No：{row[DATA_NUMBER]}  元データ行：{row[SOURCE_ROW]}  {self.position+1}/{len(self.rows)}行", 18)
        button(15, 103, 100, "一時停止" if self.playing else "再生", "play", self.playing)
        button(125, 103, 75, "速度−", "slower")
        button(205, 103, 75, "速度＋", "faster")
        text(290, 109, f"{self.speeds[self.speed_index]} データ行/秒（目安）", 17)
        button(560, 103, 100, "前のCSV", "prev_file")
        button(670, 103, 100, "次のCSV", "next_file")
        button(785, 103, 130, "拡大を戻す", "reset_zoom")
        button(930, 103, 150, "初期境界に戻す", "reset_limits")
        text(15, 151, "↑進行方向：左前10／右前9／左後2／右後1", 17)
        machine = draw_motor_frame({axis: row[label] for axis, label in MOTORS.items()}, self.boundaries)
        canvas[180:494, 10:420] = cv2.resize(machine, (410, 314), interpolation=cv2.INTER_AREA)
        for i, (axis, label) in enumerate(MOTORS.items()):
            color = SERIES_COLORS[axis]
            x = 500+i*186
            button(x, 150, 177, ("☑ " if axis in self.visible else "☐ ")+label, f"axis_{axis}", axis in self.visible)
            cv2.line(canvas, (x, 188), (x+170, 188), color, 3)
            value = row[label]
            text(15+i*310, 551, f"{label}：{'欠損' if pd.isna(value) else f'{value:g}'}", 18)
        x0, y0, x1, y1 = GRAPH
        left, right = self.view
        stamp = row[TIMESTAMP].value / 1e9
        if left <= stamp <= right:
            x = round(x0+(stamp-left)/(right-left)*(x1-x0))
            cv2.line(canvas, (x, y0), (x, y1), (50, 50, 50), 2)
        for i in range(5):
            value = pd.Timestamp((left+(right-left)*i/4)*1e9)
            text(475+i*180, 520, value.strftime("%H:%M:%S"), 14)
        text(500, 572, "帰還トルクモニタ（単位未確認）／横軸：計測日時", 16)
        text(15, 595, f"集計範囲：{self.filtered[TIMESTAMP].iloc[0]:%Y/%m/%d %H:%M:%S} ～ {self.filtered[TIMESTAMP].iloc[-1]:%Y/%m/%d %H:%M:%S}（{len(self.filtered):,}行）", 18)
        columns = [(15,"モータ"),(260,"最大値"),(450,"最小値"),(640,"平均値"),(830,"最大絶対値"),(1060,"有効件数")]
        for x, label in columns:
            text(x, 630, label, 17)
        for i, (label, stats) in enumerate(self.stats.iterrows()):
            text(15, 660+i*25, label, 17)
            for (x, name) in columns[1:]:
                value = stats[name]
                text(x, 660+i*25, "欠損" if pd.isna(value) else (str(int(value)) if name == "有効件数" else f"{value:.6g}"), 17)
        names = ["緑→黄", "黄→橙", "橙→赤", "赤→紫"]
        for i, (name, value) in enumerate(zip(names, self.boundaries)):
            button(15+i*230, 773, 215, f"{name}：{value:g}", f"limit_{i}")
        text(15, 815, "色：緑＝低／黄＝中／橙＝高／赤＝非常に高／紫＝最も高／灰＝欠損。境界以上は次の階級。", 16)
        text(15, 840, "全データ絶対値の分位点による仮の相対階級です。実際の負荷率・定格・安全限界ではありません。", 16)
        note = self.message or ("DATA No順に再生。同一秒の計測も別の行です。" if self.has_numbers else "DATA No不正・重複のため元CSV行順で再生。")
        if self.editing is not None:
            note = f"境界{self.editing+1}を入力：{self.edit_text}  ［Enterで適用／Escで取消］ {self.message}"
        text(15, 868, note[:95], 15, (170, 30, 30) if self.message else (40, 40, 40))
        rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb)
        draw = ImageDraw.Draw(image)
        for x, y, value, size, color in texts:
            draw.text((x,y), value, font=font_at(self.font,size), fill=color)
        return cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)

    def action(self, action: str) -> None:
        if action == "play":
            self.toggle_play()
        elif action in ("slower", "faster"):
            self.speed_index = max(0, min(self.speed_index + (-1 if action == "slower" else 1), len(self.speeds)-1))
        elif action.startswith("axis_"):
            axis = int(action[5:])
            self.visible.symmetric_difference_update({axis})
            self.graph_cache = None
        elif action.startswith("limit_"):
            self.editing = int(action[6:])
            self.edit_text = f"{self.boundaries[self.editing]:g}"
            self.playing = False
        elif action == "reset_limits":
            self.boundaries = self.initial_boundaries.copy()
        elif action == "reset_zoom":
            self.reset_zoom()
        elif action in ("prev_file", "next_file"):
            index = (self.file_index + (-1 if action == "prev_file" else 1)) % len(self.files)
            try:
                self.load(index)
            except (ValueError, OSError, pd.errors.ParserError) as exc:
                self.message = f"CSV読込エラー：{exc}"

    def key(self, key: int) -> bool:
        """Falseを返したら終了。数値編集時は終了キーを入力扱いにしない。"""
        if self.editing is not None:
            if key == 27:
                self.editing = None
            elif key in (10, 13):
                try:
                    limits = self.boundaries.copy()
                    limits[self.editing] = float(self.edit_text)
                    self.boundaries = list(validate_boundaries(limits))
                    self.editing, self.message = None, ""
                except ValueError:
                    self.message = "境界は0以上の有限値を、小さい順に指定してください。"
            elif key in (8, 127):
                self.edit_text = self.edit_text[:-1]
            elif 0 <= key < 128 and chr(key) in "0123456789.eE+-":
                self.edit_text += chr(key)
            return True
        if key in (27, ord("q")):
            return False
        if key == 32:
            self.toggle_play()
        elif key in (2424832, 65361, ord("a")):
            self.seek(self.position-1)
        elif key in (2555904, 65363, ord("d")):
            self.seek(self.position+1)
        return True

    def mouse(self, event, x, y, flags, _param=None) -> None:
        x0,y0,x1,y1 = GRAPH
        if event == cv2.EVENT_LBUTTONDOWN:
            for (left,top,right,bottom), action in self.buttons:
                if left <= x <= right and top <= y <= bottom:
                    self.action(action)
                    return
            if x0 <= x <= x1 and y0 <= y <= y1:
                self.drag_origin = (x, self.view)
        elif event == cv2.EVENT_LBUTTONUP:
            self.drag_origin = None
        elif event == cv2.EVENT_MOUSEMOVE and self.drag_origin is not None:
            anchor, (left,right) = self.drag_origin
            shift = (anchor-x)/(x1-x0)*(right-left)
            self.view = (left+shift,right+shift)
            self.graph_cache = None
        elif event == cv2.EVENT_MOUSEWHEEL and x0 <= x <= x1 and y0 <= y <= y1:
            delta = (flags >> 16) & 0xffff
            if delta >= 32768:
                delta -= 65536
            self.zoom(0.8 if delta > 0 else 1.25, (x-x0)/(x1-x0))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="OpenCV版・収穫機モータ負荷ビューア")
    parser.add_argument("--csv", type=Path, help="読み込むCSV。省略時はdataフォルダの先頭")
    parser.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parents[2] / "data", help="切替対象CSVのフォルダ")
    parser.add_argument("--font", help="日本語フォントのTTF/TTCパス")
    args = parser.parse_args(argv)
    files = sorted(args.data_dir.glob("*.csv"))
    if args.csv:
        files = [args.csv] + [p for p in files if p.resolve() != args.csv.resolve()]
    if not files:
        parser.error("CSVが見つかりません。--csv または --data-dir を指定してください。")
    try:
        viewer = Viewer(files, find_font(args.font))
    except (ValueError, OSError, pd.errors.ParserError) as exc:
        parser.error(str(exc))
    # GUIを起動する前に読み込みを完了し、失敗時に空ウィンドウを残さない。
    try:
        cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(WINDOW, WIDTH, HEIGHT)
        cv2.setMouseCallback(WINDOW, viewer.mouse)
        syncing = False
        def position_changed(value):
            if not syncing:
                viewer.seek(value)
        def range_changed(_value):
            if not syncing:
                viewer.set_range(cv2.getTrackbarPos("Range start", WINDOW), cv2.getTrackbarPos("Range end", WINDOW))
                sync_bars()
        def sync_bars():
            nonlocal syncing
            syncing = True
            cv2.setTrackbarMax("Position", WINDOW, max(1,len(viewer.rows)-1))
            cv2.setTrackbarPos("Position", WINDOW, viewer.position)
            for name, value in [("Range start",viewer.range_start),("Range end",viewer.range_end)]:
                cv2.setTrackbarMax(name,WINDOW,max(1,len(viewer.data)-1))
                cv2.setTrackbarPos(name,WINDOW,value)
            syncing = False
        # 各バーは一度だけ作成し、作成途中の初期発火は無視する。
        syncing = True
        cv2.createTrackbar("Position", WINDOW, 0, max(1,len(viewer.rows)-1), position_changed)
        cv2.createTrackbar("Range start", WINDOW, 0, max(1,len(viewer.data)-1), range_changed)
        cv2.createTrackbar("Range end", WINDOW, len(viewer.data)-1, max(1,len(viewer.data)-1), range_changed)
        syncing = False
        sync_bars()
        # Some HighGUI backends report the window as invisible until its first
        # frame has been shown. Render once before checking WND_PROP_VISIBLE.
        cv2.imshow(WINDOW, viewer.render())
        cv2.waitKey(1)
        previous = None
        while True:
            # Some Jetson HighGUI backends return -1 for an unsupported
            # visibility property even while the window is usable.
            if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) == 0:
                break
            viewer.advance(time.monotonic())
            state = (viewer.file_index, viewer.position, viewer.playing, viewer.speed_index,
                     viewer.range_start, viewer.range_end, tuple(viewer.boundaries), tuple(sorted(viewer.visible)),
                     viewer.view, viewer.editing, viewer.edit_text, viewer.message)
            if state != previous:
                sync_bars()
                cv2.imshow(WINDOW,viewer.render())
                previous = state
            if not viewer.key(cv2.waitKeyEx(10)):
                break
    except cv2.error as exc:
        print(f"OpenCVのGUIを起動できません。GUI対応のOpenCVとデスクトップ画面が必要です。\n{exc}")
        return 1
    finally:
        try:
            cv2.destroyAllWindows()
        except cv2.error:
            # GUIなしビルドでは終了処理自体も未実装の場合がある。
            pass
    return 0
