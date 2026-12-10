# ブロッコリー収穫機のモータ負荷可視化

開発先はこの`broccoli-analyze-turning`リポジトリです。
Streamlit版とOpenCV版を比較しながら、Jetson Orin Nano Developer Kit向けに開発します。
Windowsでの依存管理・起動はリポジトリ直下の`uv`に統一します。

## 起動（PowerShell）

```powershell
cd C:\Users\ryoug\research\broccoli-analyze-turning
uv sync
```

OpenCV版：

```powershell
uv run python opencv_app/app.py
```

Streamlit版：

```powershell
uv run python -m streamlit run streamlit_prototype/app.py
```

Pythonは`.python-version`で指定された3.13を使用します。実行に使う環境はこのリポジトリの`.venv`です。
`uv run`は必要な依存の同期も行います。別フォルダのPythonやpipによるインストールは不要です。

## 構成

```text
broccoli-analyze-turning/
├── streamlit_prototype/   # 既存Streamlit版。Pythonコードは維持
├── opencv_app/            # OpenCV版の入口・説明・テスト
├── data/                  # 計測CSV。実データはGit管理外
├── src/research_broccoli/ # OpenCV版の解析・描画と研究ノート
├── .gitignore
├── AGENTS.md
├── pyproject.toml         # 両アプリ・研究ライブラリの依存定義
├── README.md
└── uv.lock                # uvで解決した依存の固定情報
```

Streamlit版は内部のsrc、OpenCV版はルートのsrcを使用します。
既存のPythonファイルの移動・共通化は行っていません。

## CSVと操作

計測CSVを`data/`に保存します。OpenCV版は自動検索し、Streamlit版ではサイドバーから選択します。
任意の場所のCSVを指定する場合：

```powershell
uv run python opencv_app/app.py --csv "C:\path\計測.csv"
```

CSVはCP932またはUTF-8、1行目タイトル・2行目列名の形式です。元CSVは読み取り専用です。
OpenCV版はSpaceで再生・停止、Positionで再生位置、Range start/endで時間範囲を変更します。
グラフ上の各モータ名で表示を切り替え、ホイールで拡大縮小、ドラッグで左右移動できます。
色境界はボタンから編集できます。トルクの単位は未確認で、色は仮の相対階級です。

## テスト

OpenCV版：

```powershell
uv run python -m unittest discover -s opencv_app/tests
```

Streamlit版は専用srcのimportを保つため、別プロセスで次のように実行します。

```powershell
uv run --directory streamlit_prototype python -m unittest discover -s tests
```

## 依存管理とJetson

依存追加は`uv add パッケージ名`、環境同期は`uv sync`で行います。
各requirements.txtは補助的な配布用です。通常のWindows開発ではルートのpyproject.tomlとuv.lockを使用します。
CSV・ログ・仮想環境は.gitignoreで除外します。Pushや履歴の変更は明示的な依頼がある場合だけ行います。

Jetson実機は未検証です。実機ではJetPack・Python・GUI対応OpenCV・日本語フォントを先に確認します。
WindowsのPython 3.13設定をそのまま実機へ適用せず、実機の既存OpenCVを考慮して依存条件を決めます。
研究ノートと既存の研究用依存は維持しています。
