"""計測CSVの読み込みと集計。画面に依存しない解析処理。"""

from io import BytesIO
import unicodedata

import pandas as pd


MOTORS = {9: "右前（軸9）", 10: "左前（軸10）", 1: "右後（軸1）", 2: "左後（軸2）"}
TIMESTAMP = "計測日時"
DATA_NUMBER = "データ番号"
SOURCE_ROW = "元データ行"


def load_motor_csv(content: bytes) -> tuple[pd.DataFrame, list[str]]:
    """タイトル行を除いて読み込み、不正値は欠損として報告する。"""
    for encoding in ("utf-8-sig", "cp932"):
        try:
            raw = pd.read_csv(BytesIO(content), encoding=encoding, skiprows=1)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError("CSVの文字コードを読み取れません。CP932またはUTF-8で保存されたCSVを指定してください。")

    # 実測ファイルの半角カナと空白を正規化し、列順には依存しない。
    normalized = {
        "".join(unicodedata.normalize("NFKC", str(col)).split()): col
        for col in raw.columns
    }
    required = ["DATE", "TIME", *(f"軸{axis}帰還トルクモニタ" for axis in MOTORS)]
    missing = [name for name in required if name not in normalized]
    if missing:
        raise ValueError("必要な列がありません：" + "、".join(missing))

    timestamps = pd.to_datetime(
        raw[normalized["DATE"]].astype(str).str.strip()
        + " "
        + raw[normalized["TIME"]].astype(str).str.strip(),
        format="%Y/%m/%d %H:%M:%S",
        errors="coerce",
    )
    data = pd.DataFrame({TIMESTAMP: timestamps})
    # 元の行とDATA Noを保持し、同一秒の計測を一意に追跡する。
    data[SOURCE_ROW] = raw.index + 1
    number_column = normalized.get("DATANo")
    data[DATA_NUMBER] = raw[number_column] if number_column is not None else pd.NA
    messages = []
    invalid_dates = int(timestamps.isna().sum())
    if invalid_dates:
        messages.append(f"日時が不正または欠損している{invalid_dates:,}行を解析対象から除外しました。")
    for axis, label in MOTORS.items():
        values = pd.to_numeric(raw[normalized[f"軸{axis}帰還トルクモニタ"]], errors="coerce")
        values = values.replace([float("inf"), float("-inf")], float("nan"))
        data[label] = values
        count = int(values[timestamps.notna()].isna().sum())
        if count:
            messages.append(f"{label}：数値が不正または欠損している{count:,}件はグラフの欠損とし、統計から除外します。")

    # 同じ秒の複数計測も、元の行順を保って残す。補間や間引きはしない。
    data = data.dropna(subset=[TIMESTAMP]).sort_values(TIMESTAMP, kind="stable").reset_index(drop=True)
    if data.empty:
        raise ValueError("解析できる日時データがありません。DATEとTIMEの値を確認してください。")
    return data, messages


def filter_time_range(data: pd.DataFrame, start, end) -> pd.DataFrame:
    """開始・終了日時を含む計測行を返す。"""
    if start > end:
        raise ValueError("開始日時は終了日時以前にしてください。")
    return data.loc[data[TIMESTAMP].between(start, end)].copy()


def motor_statistics(data: pd.DataFrame) -> pd.DataFrame:
    """符号付きの値を保持し、最大絶対値だけ絶対値で集計する。"""
    values = data[list(MOTORS.values())]
    return pd.DataFrame({
        "最大値": values.max(),
        "最小値": values.min(),
        "平均値": values.mean(),
        "最大絶対値": values.abs().max(),
        "有効件数": values.count(),
    }).rename_axis("モータ")
