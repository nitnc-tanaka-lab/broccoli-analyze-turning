# Streamlit 版モータ負荷可視化

4軸の帰還トルクモニタの時系列と基本統計量を表示する比較用プロトタイプです。

リポジトリのルートから PowerShell で以下を実行します。Python 3.13 を使用します。

```powershell
Set-Location streamlit_prototype
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1
```

サイドバーの「計測CSVを選択」から、手元の計測CSVを指定します。1行目がタイトルで、2行目が列名のログに対応しています。

解析処理は `src/research_broccoli/motor_data.py` にあります。テストはプロトタイプのディレクトリで次のコマンドから実行できます。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```