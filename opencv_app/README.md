# OpenCV版

画面・解析・描画の実装はリポジトリ直下の`src/research_broccoli/`にあります。
このフォルダは起動ファイル、依存条件、テストをまとめます。
動作確認済みの`C:/research_broccoli`のOpenCV版をコピーし、元の版は変更していません。
変更した動作は、デフォルトのCSV検索先をこのリポジトリ直下の`data/`にした点です。

## 起動

リポジトリ直下から専用環境で実行します。

```powershell
py -3.13 -m venv opencv_app/.venv
.\opencv_app\.venv\Scripts\python.exe -m pip install -r opencv_app/requirements.txt
.\opencv_app\.venv\Scripts\python.exe opencv_app/app.py
```

CSVがなければ`data/`へ計測CSVを保存するか、`--csv "ファイルパス"`で指定します。
`--data-dir`による検索先変更と、`--font`による日本語TTF/TTCの指定もできます。

## 操作

- 再生／一時停止：ボタンまたはSpace。
- 再生位置：下部のPosition。左右矢印またはA/Dで1行ずつ移動。
- 時間範囲：Range start / Range end。両端日時と同一秒の計測行を含む。
- モータ選択：グラフ上の各モータ名をクリック。
- グラフの拡大縮小：ホイール。左右移動：ドラッグ。「拡大を戻す」で復帰。
- 色境界：ボタンをクリックし、Backspaceで消去して入力、Enterで適用、Escで取消。
- CSV切替：「前のCSV」「次のCSV」。
- 終了：Q、Esc、または閉じるボタン。

上が進行方向で、左前＝軸10、右前＝軸9、左後＝軸2、右後＝軸1。
帰還トルクモニタの絶対値の分布で5色に分類し、欠損は灰色です。
初期境界は全4軸・全期間の20/40/60/80パーセンタイルで、実際の負荷率や安全限界ではありません。
同じ秒でもDATA Noで行を区別します。番号が不正・重複なら元CSV行順で再生します。
画面の数値とグラフは元の符号を保持します。単位は未確認で換算しません。

## Jetson

Orin Nano Developer Kit向けですが、実機は未検証です。
Python 3.10以上、GUI対応OpenCV、日本語フォントが必要です。CUDAは必須ではありません。
システムOpenCVが利用できる場合は、既存環境を上書きせず次のように専用環境を作成します。

```bash
python3 -m venv --system-site-packages opencv_app/.venv
source opencv_app/.venv/bin/activate
python -m pip install -r opencv_app/requirements-jetson.txt
python opencv_app/app.py
```

JetPack・Python・既存OpenCVのバージョンを先に確認してください。
Jetson用requirementsにはOpenCVを含めません。GUIなしのheadless版ではウィンドウを起動できません。

## テスト

リポジトリ直下から実行します。

```powershell
.\opencv_app\.venv\Scripts\python.exe -m unittest discover -s opencv_app/tests
```
