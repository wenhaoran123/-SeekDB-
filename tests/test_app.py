"""端到端测试：权限、事务、异常、检索与业务数据的关联。

运行：
    python -m pytest tests -v
"""
import shutil
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402
from app.services import library  # noqa: E402


@pytest.fixture(scope="session")
def base_db(tmp_path_factory):
    path = tmp_path_factory.mktemp("base") / "library.db"
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))
    conn.executescript((ROOT / "sql" / "seed.sql").read_text(encoding="utf-8"))
    conn.commit()
    conn.close()
    return path


@pytest.fixture(scope="session")
def vector_dir(tmp_path_factory, base_db):
    """用基准库构建一次向量索引，后续用例共享（图书 id 与内容不变）。"""
    vdir = tmp_path_factory.mktemp("vec")
    app = create_app({"TESTING": True, "DB_PATH": base_db, "VECTOR_DIR": vdir})
    with app.app_context():
        library.rebuild_index()
    return vdir


@pytest.fixture()
def app(tmp_path, base_db, vector_dir):
    db = tmp_path / "library.db"
    shutil.copyfile(base_db, db)
    for suffix in ("-wal", "-shm"):
        side = Path(str(base_db) + suffix)
        if side.exists():
            shutil.copyfile(side, Path(str(db) + suffix))
    return create_app({"TESTING": True, "DB_PATH": db, "VECTOR_DIR": vector_dir,
                       "SECRET_KEY": "test"})


@pytest.fixture()
def client(app):
    return app.test_client()


def login(client, username="reader01", password="123456"):
    return client.post("/login", data={"username": username, "password": password},
                       follow_redirects=True)


def open_borrow_id(app, reader_id, book_id=None):
    with app.app_context():
        from app.db import query_one

        if book_id is None:
            row = query_one("SELECT id FROM borrow WHERE reader_id=? AND status='borrowed' "
                            "ORDER BY id DESC LIMIT 1", (reader_id,))
        else:
            row = query_one("SELECT id FROM borrow WHERE reader_id=? AND book_id=? AND status='borrowed'",
                            (reader_id, book_id))
        return row["id"] if row else None


def fetch(app, sql, params=()):
    with app.app_context():
        from app.db import query_all

        return query_all(sql, params)


# ---------------- 登录与角色 ----------------

def test_login_required(client):
    resp = client.get("/books")
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_login_success(client):
    resp = login(client)
    assert resp.status_code == 200
    assert "图书目录" in resp.get_data(as_text=True)


def test_reader_cannot_access_admin(client):
    login(client)
    assert client.get("/admin/").status_code == 403
    assert client.get("/admin/books").status_code == 403


def test_admin_can_access_admin(client):
    login(client, "admin")
    assert client.get("/admin/").status_code == 200


# ---------------- 借书事务与异常 ----------------

def test_borrow_success_and_consistency(app, client):
    login(client, "reader01")
    before = fetch(app, "SELECT available_copies FROM book WHERE id=2")[0]["available_copies"]
    resp = client.post("/borrow/2", follow_redirects=True)
    text = resp.get_data(as_text=True)
    assert "借阅成功" in text
    after = fetch(app, "SELECT available_copies FROM book WHERE id=2")[0]["available_copies"]
    assert after == before - 1
    rows = fetch(app, "SELECT * FROM borrow WHERE reader_id=1 AND book_id=2 AND status='borrowed'")
    assert len(rows) == 1
    audit = fetch(app, "SELECT * FROM audit_log WHERE action='BORROW' ORDER BY id DESC LIMIT 1")
    assert audit and audit[0]["entity_id"] == rows[0]["id"]


def test_borrow_out_of_stock(app, client):
    login(client, "reader01")
    with app.app_context():
        from app.db import tx

        with tx() as conn:
            conn.execute("UPDATE book SET available_copies=0 WHERE id=3")
    resp = client.post("/borrow/3", follow_redirects=True)
    assert "库存不足" in resp.get_data(as_text=True)
    assert fetch(app, "SELECT available_copies FROM book WHERE id=3")[0]["available_copies"] == 0
    assert not fetch(app, "SELECT 1 FROM borrow WHERE reader_id=1 AND book_id=3 AND status='borrowed'")


def test_borrow_duplicate_refused(app, client):
    login(client, "reader01")
    before = fetch(app, "SELECT available_copies FROM book WHERE id=14")[0]["available_copies"]
    resp = client.post("/borrow/14", follow_redirects=True)
    assert "重复借阅" in resp.get_data(as_text=True)
    assert fetch(app, "SELECT available_copies FROM book WHERE id=14")[0]["available_copies"] == before


def test_borrow_limit(app, client):
    login(client, "reader03")
    with app.app_context():
        from app.db import tx

        with tx() as conn:
            conn.execute("UPDATE reader SET max_borrow=2 WHERE id=3")
    resp = client.post("/borrow/2", follow_redirects=True)
    assert "借阅上限" in resp.get_data(as_text=True)


def test_frozen_reader_cannot_borrow(app, client):
    login(client, "reader02")
    with app.app_context():
        from app.db import tx

        with tx() as conn:
            conn.execute("UPDATE user SET status='frozen' WHERE username='reader02'")
    resp = client.post("/borrow/3", follow_redirects=True)
    assert "冻结" in resp.get_data(as_text=True) or "请先登录" in resp.get_data(as_text=True)


# ---------------- 归还、续借、丢失 ----------------

def test_return_success_then_duplicate(app, client):
    login(client, "reader01")
    bid = open_borrow_id(app, 1, book_id=14)
    before = fetch(app, "SELECT available_copies FROM book WHERE id=14")[0]["available_copies"]
    resp = client.post(f"/return/{bid}", follow_redirects=True)
    assert "归还成功" in resp.get_data(as_text=True)
    assert fetch(app, "SELECT available_copies FROM book WHERE id=14")[0]["available_copies"] == before + 1
    resp2 = client.post(f"/return/{bid}", follow_redirects=True)
    assert "不能重复归还" in resp2.get_data(as_text=True)
    assert fetch(app, "SELECT available_copies FROM book WHERE id=14")[0]["available_copies"] == before + 1


def test_return_others_forbidden(app, client):
    login(client, "reader02")
    bid = open_borrow_id(app, 1, book_id=14)
    resp = client.post(f"/return/{bid}", follow_redirects=True)
    assert "他人" in resp.get_data(as_text=True)
    row = fetch(app, "SELECT status FROM borrow WHERE id=?", (bid,))[0]
    assert row["status"] == "borrowed"


def test_overdue_fine(app, client):
    login(client, "admin")
    bid = open_borrow_id(app, 5, book_id=21)
    with app.app_context():
        from app.db import tx

        with tx() as conn:
            conn.execute("UPDATE borrow SET due_date=? WHERE id=?",
                         ((date.today() - timedelta(days=10)).isoformat(), bid))
    resp = client.post(f"/return/{bid}", follow_redirects=True)
    text = resp.get_data(as_text=True)
    assert "逾期 10 天" in text
    row = fetch(app, "SELECT fine, status FROM borrow WHERE id=?", (bid,))[0]
    assert row["status"] == "returned"
    assert abs(row["fine"] - 2.0) < 1e-6


def test_renew_limit(app, client):
    login(client, "reader01")
    bid = open_borrow_id(app, 1, book_id=14)
    with app.app_context():
        from app.db import tx

        with tx() as conn:
            conn.execute("UPDATE borrow SET renew_count=2 WHERE id=?", (bid,))
    resp = client.post(f"/renew/{bid}", follow_redirects=True)
    assert "续借次数已达上限" in resp.get_data(as_text=True)


def test_mark_lost_reduces_total(app, client):
    login(client, "admin")
    bid = open_borrow_id(app, 5, book_id=21)
    before = fetch(app, "SELECT total_copies, available_copies FROM book WHERE id=21")[0]
    resp = client.post(f"/admin/lost/{bid}", follow_redirects=True)
    assert "已标记丢失" in resp.get_data(as_text=True)
    after = fetch(app, "SELECT total_copies, available_copies FROM book WHERE id=21")[0]
    assert after["total_copies"] == before["total_copies"] - 1
    assert after["available_copies"] == before["available_copies"]


# ---------------- 图书维护校验 ----------------

def test_delete_book_with_open_borrow_refused(app, client):
    login(client, "admin")
    resp = client.post("/admin/books/1/delete", follow_redirects=True)
    assert "不能删除" in resp.get_data(as_text=True)
    assert fetch(app, "SELECT 1 FROM book WHERE id=1")


def test_update_copies_less_than_borrowed_refused(app, client):
    login(client, "admin")
    resp = client.post("/admin/books/1/edit", data={
        "title": "三体", "isbn": "9787536692930", "category_id": "2", "authors": "刘慈欣",
        "publisher": "重庆出版社", "publish_year": "2008", "price": "23",
        "total_copies": "0", "shelf_location": "C-01-01", "summary": "三体",
    }, follow_redirects=True)
    assert "不能小于当前在借数量" in resp.get_data(as_text=True)


def test_invalid_isbn_rejected(app, client):
    login(client, "admin")
    resp = client.post("/admin/books/new", data={
        "title": "测试图书", "isbn": "abc", "category_id": "1", "authors": "测试作者",
        "publisher": "测试社", "publish_year": "2024", "price": "10",
        "total_copies": "1", "shelf_location": "T-01", "summary": "测试",
    }, follow_redirects=True)
    assert "ISBN" in resp.get_data(as_text=True)


# ---------------- 智能检索 ----------------

def test_semantic_search_links_business_data(app, client):
    login(client, "reader01")
    resp = client.get("/search?q=人工智能与未来社会的科幻小说")
    assert resp.status_code == 200
    text = resp.get_data(as_text=True)
    assert "命中" in text
    assert "三体" in text


def test_semantic_search_available_filter(app, client):
    login(client, "reader01")
    resp = client.get("/search?q=机器学习与深度学习&available=1")
    text = resp.get_data(as_text=True)
    assert resp.status_code == 200
    assert "命中" in text


def test_vector_index_consistency(app, client):
    login(client, "admin")
    with app.app_context():
        from app.db import query_one
        from app import vector

        books = query_one("SELECT COUNT(*) AS c FROM book")["c"]
        assert vector.count() == books
