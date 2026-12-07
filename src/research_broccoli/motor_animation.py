"""画面に依存しない負荷階級とデータ番号順の再生準備。"""

import pandas as pd

from .motor_data import DATA_NUMBER, MOTORS, SOURCE_ROW, TIMESTAMP


def default_boundaries(data: pd.DataFrame) -> list[float]:
    """全軸・全期間の有効な絶対値の分位点を仮の境界とする。"""
    values = data[list(MOTORS.values())].abs().stack().dropna()
    if values.empty:
        return [0.0] * 4
    return [float(value) for value in values.quantile([0.2, 0.4, 0.6, 0.8])]


def playback_rows(data: pd.DataFrame) -> tuple[pd.DataFrame, bool]:
    """DATA No順に並べる。不正・重複番号があれば元行順を用いる。"""
    numbers = pd.to_numeric(data[DATA_NUMBER], errors="coerce")
    valid = numbers.notna().all() and not numbers.duplicated().any()
    valid = bool(valid and numbers.abs().lt(float("inf")).all())
    if valid:
        order = numbers.sort_values(kind="stable").index
        return data.loc[order].reset_index(drop=True), True
    return data.sort_values(SOURCE_ROW, kind="stable").reset_index(drop=True), False


