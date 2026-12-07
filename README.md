# ブロッコリー収穫機のモータ負荷可視化

Streamlit版とOpenCV版を比較しながら、Jetson Orin Nano Developer Kit向けに開発する研究用リポジトリです。

```text
broccoli-analyze-turning/
├── streamlit_prototype/       # 既存Streamlit＋Plotly版（変更なし）
│   ├── app.py
│   ├── src/research_broccoli/ # 既存プロトタイプ専用の解析処理
│   ├── tests/
│   └── requirements.txt
├── opencv_app/
│   ├── app.py                # OpenCV版の入口
│   ├── requirements.txt      # PC用
│   ├── requirements-jetson.txt
│   ├── tests/
│   └── README.md
├── data/                     # ローカルCSV。研究ログはGit管理外
├── src/research_broccoli/
│   ├── __init__.py           # 既存ファイルを維持
│   ├── main.ipynb            # 既存研究ノートを維持
│   ├── motor_data.py         # CSV読み込み・時間抽出・統計
│   ├── motor_animation.py    # データ番号順・初期色境界
│   ├── motor_render.py       # OpenCV模式図描画
│   └── opencv_viewer.py      # OpenCV画面・グラフ・再生操作
├── .gitignore
├── AGENTS.md
├── pyproject.toml            # 既存の研究環境（維持）
├── README.md
└── uv.lock                   # 既存の研究環境（維持）
```

## 比較の方針

Streamlit版は内部の`src`を使い、OpenCV版はルートの`src`を使います。
両者には現時点でトルク解析処理のコピーがあります。既存Streamlit版の挙動を変えないため、共通化は行っていません。
各アプリの環境を分け、同名モジュールの混在を防ぐためテストも別プロセスで実行します。

## Streamlit版の起動（PowerShell）

リポジトリ直下から実行します。既存環境があれば仮想環境の作成・インストールは不要です。

```powershell
Set-Location streamlit_prototype
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1
```

サイドバーの「計測CSVを選択」でルートの`data/`に保存したCSVを指定します。
既存ソースの保存済みCSV検索先は変更していません。比較用のこの版は4軸グラフ・時間範囲・統計表示のプロトタイプです。

## OpenCV版の起動（PowerShell）

リポジトリ直下から実行します。現在のPC用依存条件はPython 3.10以上です。

```powershell
py -3.13 -m venv opencv_app/.venv
.\opencv_app\.venv\Scripts\python.exe -m pip install -r opencv_app/requirements.txt
.\opencv_app\.venv\Scripts\python.exe opencv_app/app.py
```

デフォルトではルートの`data/`からCSVを探します。別の場所のCSVも指定できます。

```powershell
.\opencv_app\.venv\Scripts\python.exe opencv_app/app.py --csv "C:\path\計測.csv"
```

OpenCV版は現在値・4輪模式図・時系列グラフの縦線を同期再生します。
再生速度、時間範囲、表示モータ、色境界を変更できます。詳細は`opencv_app/README.md`を参照してください。

## データとGit

CSVはCP932またはUTF-8、1行目タイトル・2行目列名の形式です。元CSVは読み取り専用で使用します。
`data/`の実データ、各`.venv/`、CSV・ログ・圧縮ログは`.gitignore`で除外します。
`data/README.md`と`.gitkeep`は空フォルダの説明・保持のため管理対象です。
すでに追跡済みのファイルにはignoreが効かないため、ログを追加する前に`git status`で確認してください。
本整理では研究ログのコピー・移動、Push、コミット、Git履歴の変更は行っていません。

## テスト

OpenCV版はリポジトリ直下から実行します。

```powershell
.\opencv_app\.venv\Scripts\python.exe -m unittest discover -s opencv_app/tests
```

Streamlit版は別ターミナルでそのフォルダに移動して実行します。

```powershell
Set-Location streamlit_prototype
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

ルートの`pyproject.toml`・`uv.lock`・研究ノートは既存の研究環境として維持しています。
OpenCV版の起動に`uv run`を使う場合、ルート研究環境とは依存が異なる点に注意してください。まずは上記の専用環境を使用します。

Jetson実機は未検証です。JetPack・Python・GUI対応OpenCV・日本語フォントを確認してから実機の環境を構築してください。
