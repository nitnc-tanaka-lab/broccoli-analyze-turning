"""ブロッコリー収穫機のモータ負荷可視化画面。"""

from datetime import timedelta
import hashlib
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.research_broccoli.motor_data import (
    MOTORS, TIMESTAMP, filter_time_range, load_motor_csv, motor_statistics,
)


DATA_DIR = Path(__file__).resolve().parent / "src" / "research_broccoli" / "data"
COLORS = {9: "#0072B2", 10: "#E69F00", 1: "#009E73", 2: "#CC79A7"}


@st.cache_data(max_entries=4, show_spinner="計測CSVを読み込んでいます…")
def cached_load(content: bytes) -> tuple[pd.DataFrame, list[str]]:
    """同一内容のCSVは再読み込みを省く。"""
    return load_motor_csv(content)


st.set_page_config(page_title="収穫機のモータ負荷", layout="wide")
st.title("収穫機のモータ負荷")
st.write("手動旋回時の4輪の帰還トルクモニタを比較します。単位は未確認のため、CSVの値をそのまま表示します。")

with st.sidebar:
    st.header("計測データ")
    uploaded = st.file_uploader("計測CSVを選択", type=["csv"], key="csv_upload")
    files = sorted(DATA_DIR.glob("*.csv"))
    chosen = None
    if uploaded is None and files:
        chosen = st.selectbox("保存済みCSV", files, format_func=lambda p: p.name, key="local_csv")
    st.caption("1行目はタイトル、2行目は列名のCSVに対応しています。元ファイルは変更しません。")
    st.header("表示するモータ")
    selected = [
        label for axis, label in MOTORS.items()
        if st.checkbox(label, value=True, key=f"motor_{axis}")
    ]

if uploaded is None and chosen is None:
    st.info("サイドバーから計測CSVを選択してください。")
    st.stop()

try:
    content = uploaded.getvalue() if uploaded is not None else chosen.read_bytes()
    data, messages = cached_load(content)
except (OSError, ValueError, pd.errors.ParserError) as exc:
    st.error(f"CSVを読み込めませんでした：{exc}")
    st.stop()

st.caption(f"ファイル：{uploaded.name if uploaded is not None else chosen.name}")
for message in messages:
    st.warning(message)

st.subheader("時間範囲")
first = data[TIMESTAMP].iloc[0].to_pydatetime()
last = data[TIMESTAMP].iloc[-1].to_pydatetime()
st.caption(f"計測範囲：{first:%Y/%m/%d %H:%M:%S} ～ {last:%Y/%m/%d %H:%M:%S} ／ {len(data):,}行")
if first < last:
    # ファイル変更時には範囲選択を初期化する。
    source_id = hashlib.sha256(content).hexdigest()
    start, end = st.slider(
        "表示・集計する時間範囲（両端を含む）",
        min_value=first, max_value=last, value=(first, last),
        step=timedelta(seconds=1), format="YYYY/MM/DD HH:mm:ss", key=f"range_{source_id}",
    )
else:
    start, end = first, last

filtered = filter_time_range(data, start, end)
st.caption(f"選択範囲：{start:%Y/%m/%d %H:%M:%S} ～ {end:%Y/%m/%d %H:%M:%S} ／ {len(filtered):,}行")

st.subheader("モータ負荷の時系列")
if filtered.empty:
    st.info("選択した時間範囲には計測データがありません。")
elif not selected:
    st.info("サイドバーで表示するモータを1つ以上選択してください。")
else:
    figure = go.Figure()
    for axis, label in MOTORS.items():
        if label in selected:
            figure.add_trace(go.Scattergl(
                x=filtered[TIMESTAMP], y=filtered[label], name=label,
                mode="lines+markers" if len(filtered) < 2 else "lines",
                line={"color": COLORS[axis], "width": 1.5}, connectgaps=False,
                hovertemplate="%{x|%Y/%m/%d %H:%M:%S}<br>帰還トルクモニタ：%{y}<extra>%{fullData.name}</extra>",
            ))
    figure.update_layout(
        height=500, xaxis_title="計測日時", yaxis_title="帰還トルクモニタ（単位未確認）",
        hovermode="x unified", legend={"orientation": "h", "y": 1.12},
        xaxis={"tickformat": "%H:%M:%S", "rangeslider": {"visible": True}},
        margin={"t": 65, "b": 40},
    )
    st.plotly_chart(figure, width="stretch", config={"scrollZoom": True, "displaylogo": False},
                    alt="選択したモータの帰還トルクモニタの時系列")
st.caption("グラフ上のドラッグやホイールで拡大・縮小、ダブルクリックで表示を戻せます。グラフ内の拡大や凡例操作は、下の統計量の集計範囲を変更しません。")

st.subheader("基本統計量")
st.caption("時間範囲内の全4モータを集計します。表示モータの選択には依存しません。平均値は各計測行の算術平均で、最大絶対値は絶対値の最大です。")
if not filtered.empty:
    st.dataframe(motor_statistics(filtered), width="stretch", alt="選択時間範囲の4モータの基本統計量")
st.caption("同一秒に複数の計測行がある場合も、そのまま表示・集計します。秒未満の時刻の補間や旋回指令の推定は行いません。")
