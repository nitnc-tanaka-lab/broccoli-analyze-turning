"""リポジトリ直下の解析・描画モジュールでOpenCV版を起動する。"""

from pathlib import Path
import sys

# 起動時の作業ディレクトリに依存せず、ルートのsrcを読み込む。
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.research_broccoli.opencv_viewer import main


if __name__ == "__main__":
    raise SystemExit(main())
