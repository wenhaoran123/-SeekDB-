"""构建/重建 SeekDB 向量索引。

用法：
    python scripts/build_index.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402
from app.services import library  # noqa: E402


def main():
    app = create_app()
    with app.app_context():
        result = library.rebuild_index()
        print(f"向量索引构建完成：写入 {result['indexed']} 本，跳过 {result['skipped']} 本，"
              f"耗时 {result['seconds']:.2f} 秒")
        print("向量库目录：", app.config["VECTOR_DIR"])


if __name__ == "__main__":
    main()
