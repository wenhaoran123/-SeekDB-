"""业务库与向量索引的一致性对账。

检查三件事：
  1. book 表中的每本书是否都有向量（缺索引）；
  2. 向量库中是否存在已删除图书的“孤儿向量”；
  3. 图书内容哈希是否与 book_index 台账一致（改过但没同步）。

用法：
    python scripts/sync_check.py          # 只检查
    python scripts/sync_check.py --fix    # 自动修复（补写/删除/重建）
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app, vector  # noqa: E402
from app.db import query_all  # noqa: E402
from app.services import library  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fix", action="store_true")
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        books = query_all(
            """SELECT b.id, b.title, b.summary, c.name AS category_name,
                      (SELECT GROUP_CONCAT(a.name,' / ') FROM book_author ba
                         JOIN author a ON a.id=ba.author_id WHERE ba.book_id=b.id) AS authors
                 FROM book b JOIN category c ON c.id=b.category_id""")
        ledger = {r["book_id"]: r["content_hash"] for r in query_all("SELECT * FROM book_index")}
        stored = {}
        coll = vector._collection()
        res = coll.get(include=["metadatas"])
        for rid in res["ids"]:
            try:
                stored[int(rid)] = rid
            except ValueError:
                continue

        db_ids = {b["id"] for b in books}
        missing, stale, orphan = [], [], []
        for b in books:
            text = vector.build_book_text(b, b["authors"], b["category_name"])
            h = vector.content_hash(text)
            if b["id"] not in stored:
                missing.append(b["id"])
            elif ledger.get(b["id"]) != h:
                stale.append(b["id"])
        for bid in stored:
            if bid not in db_ids:
                orphan.append(bid)

        print(f"业务图书 {len(db_ids)} 本，向量 {len(stored)} 条")
        print(f"缺少向量：{len(missing)} {missing[:10]}")
        print(f"内容已过期：{len(stale)} {stale[:10]}")
        print(f"孤儿向量：{len(orphan)} {orphan[:10]}")

        if args.fix and (missing or stale or orphan):
            for bid in orphan:
                vector.delete_book(bid)
            for b in books:
                if b["id"] in missing or b["id"] in stale:
                    text = vector.build_book_text(b, b["authors"], b["category_name"])
                    vector.upsert_book(b["id"], text)
                    with __import__("app.db", fromlist=["tx"]).tx() as conn:
                        conn.execute(
                            "INSERT INTO book_index (book_id, content_hash, indexed_at) "
                            "VALUES (?,?,datetime('now','localtime')) "
                            "ON CONFLICT(book_id) DO UPDATE SET content_hash=excluded.content_hash, "
                            "indexed_at=excluded.indexed_at",
                            (b["id"], vector.content_hash(text)))
            print("已修复")
        elif missing or stale or orphan:
            print("存在不一致，可加 --fix 修复，或在管理台点击“重建向量索引”")


if __name__ == "__main__":
    main()
