"""初始化数据库：建表 + 导入种子数据。

用法：
    python scripts/init_db.py            # 建表并在空库时导入种子
    python scripts/init_db.py --reset    # 删除旧库与向量目录后重建
"""
import argparse
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import Config  # noqa: E402
from scripts.make_seed import main as make_seed  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="清空业务库与向量库")
    parser.add_argument("--skip-seed", action="store_true")
    args = parser.parse_args()

    db_path = Config.DB_PATH
    if args.reset:
        if db_path.exists():
            db_path.unlink()
        for suffix in ("-wal", "-shm"):
            side = Path(str(db_path) + suffix)
            if side.exists():
                side.unlink()
        if Config.VECTOR_DIR.exists():
            shutil.rmtree(Config.VECTOR_DIR)
        print("已清空旧业务库与向量目录")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    seed_path = ROOT / "sql" / "seed.sql"
    if not seed_path.exists():
        make_seed()
        seed_path = ROOT / "sql" / "seed.sql"

    conn = sqlite3.connect(str(db_path), isolation_level=None)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))

    count = conn.execute("SELECT COUNT(*) FROM book").fetchone()[0]
    if count == 0 and not args.skip_seed:
        sql = seed_path.read_text(encoding="utf-8")
        try:
            conn.executescript("BEGIN;\n" + sql + "\nCOMMIT;")
        except Exception:
            conn.execute("ROLLBACK")
            raise
        print("已导入种子数据")
    else:
        print(f"业务库已有 {count} 条图书，跳过种子导入")

    stats = {
        "book": conn.execute("SELECT COUNT(*) FROM book").fetchone()[0],
        "author": conn.execute("SELECT COUNT(*) FROM author").fetchone()[0],
        "reader": conn.execute("SELECT COUNT(*) FROM reader").fetchone()[0],
        "borrow": conn.execute("SELECT COUNT(*) FROM borrow").fetchone()[0],
        "open": conn.execute("SELECT COUNT(*) FROM borrow WHERE status='borrowed'").fetchone()[0],
    }
    conn.close()
    print("初始化完成：", stats)
    print("业务库：", db_path)


if __name__ == "__main__":
    main()
