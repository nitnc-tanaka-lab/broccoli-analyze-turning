"""OpenCVによる4輪模式図。Streamlitやウィンドウ管理に依存しない。"""

from collections.abc import Mapping, Sequence
import math

import cv2
import numpy as np


# OpenCVの色順はBGR。軸10・9が前、軸2・1が後ろ。
LOAD_COLORS = ((44, 160, 44), (0, 207, 241), (0, 140, 255), (40, 39, 214), (189, 103, 148))
MISSING_COLOR = (153, 153, 153)
WHEEL_RECTS = {
    10: (75, 85, 175, 195),
    9: (425, 85, 525, 195),
    2: (75, 285, 175, 395),
    1: (425, 285, 525, 395),
}


def validate_boundaries(boundaries: Sequence[float]) -> tuple[float, ...]:
    """非負・有限・昇順の4境界を検証する。同値境界も許可する。"""
    values = tuple(float(value) for value in boundaries)
    if (len(values) != 4 or any(not math.isfinite(value) or value < 0 for value in values)
            or any(a > b for a, b in zip(values, values[1:]))):
        raise ValueError("境界は0以上の有限な数値4個を、小さい順に指定してください。")
    return values


def load_color(value: float | None, boundaries: Sequence[float]) -> tuple[int, int, int]:
    """符号によらず絶対値で分類し、欠損・無限大は灰色とする。"""
    limits = validate_boundaries(boundaries)
    if value is None or not math.isfinite(float(value)):
        return MISSING_COLOR
    return LOAD_COLORS[sum(abs(float(value)) >= limit for limit in limits)]


def draw_motor_frame(
    values: Mapping[int, float | None], boundaries: Sequence[float],
) -> np.ndarray:
    """600×460のBGR画像を返す。cv2.imshowにもそのまま渡せる。"""
    limits = validate_boundaries(boundaries)
    frame = np.full((460, 600, 3), 248, dtype=np.uint8)
    cv2.rectangle(frame, (195, 65), (405, 415), (222, 228, 232), cv2.FILLED)
    cv2.rectangle(frame, (195, 65), (405, 415), (80, 80, 80), 2)
    cv2.arrowedLine(frame, (300, 55), (300, 10), (60, 60, 60), 3, tipLength=0.3)
    # Hersheyフォントは日本語非対応のため、画像内は軸番号・数値を表示する。
    # 日本語の位置名・凡例は利用する画面側で付ける。
    for axis, (x0, y0, x1, y1) in WHEEL_RECTS.items():
        value = values.get(axis)
        cv2.rectangle(frame, (x0, y0), (x1, y1), load_color(value, limits), cv2.FILLED)
        cv2.rectangle(frame, (x0, y0), (x1, y1), (45, 45, 45), 2)
        cv2.putText(frame, f"{axis}", (x0 + 30, y0 + 65), cv2.FONT_HERSHEY_SIMPLEX,
                    0.9, (0, 0, 0), 2, cv2.LINE_AA)
        label = "--" if value is None or not math.isfinite(float(value)) else f"{float(value):g}"
        cv2.putText(frame, label, (x0, y1 + 30), cv2.FONT_HERSHEY_SIMPLEX,
                    0.65, (40, 40, 40), 1, cv2.LINE_AA)
    return frame
