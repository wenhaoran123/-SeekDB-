"""图书馆业务服务层：所有写操作都在显式事务中完成，并在服务端做校验。

校验不依赖前端：即使直接调用接口或伪造表单，也会在这里被拦截。
"""
import re
from datetime import date, datetime, timedelta

from flask import current_app

from .. import vector
from ..db import query_all, query_one, tx

ISBN_RE = re.compile(r"^[0-9Xx\-]{10,17}$")


class BusinessError(Exception):
    """业务规则冲突，交给路由层转成提示信息。"""

    def __init__(self, message, code="BUSINESS_RULE"):
        super().__init__(message)
        self.message = message
        self.code = code


class PermissionError_(BusinessError):
    def __init__(self, message="无权执行该操作"):
        super().__init__(message, code="FORBIDDEN")


def _today():
    return date.today()


def _log(conn, user_id, action, entity, entity_id=None, detail=""):
    conn.execute(
        "INSERT INTO audit_log (user_id, action, entity, entity_id, detail) VALUES (?,?,?,?,?)",
        (user_id, action, entity, entity_id, detail),
    )


# ---------------- 查询 ----------------

def list_categories():
    return query_all(
        "SELECT c.id, c.name, COUNT(b.id) AS book_count "
        "FROM category c LEFT JOIN book b ON b.category_id = c.id "
        "GROUP BY c.id ORDER BY c.name"
    )


def list_books(keyword="", category_id=None, only_available=False, page=1, per_page=8):
    where, params = ["1=1"], []
    if keyword:
        where.append("(b.title LIKE ? OR b.summary LIKE ? OR b.isbn LIKE ? "
                     "OR EXISTS (SELECT 1 FROM book_author ba JOIN author a ON a.id=ba.author_id "
                     "WHERE ba.book_id=b.id AND a.name LIKE ?))")
        like = f"%{keyword}%"
        params += [like, like, like, like]
    if category_id:
        where.append("b.category_id = ?")
        params.append(int(category_id))
    if only_available:
        where.append("b.status='available' AND b.available_copies > 0")
    cond = " AND ".join(where)

    total = query_one(f"SELECT COUNT(*) AS c FROM book b WHERE {cond}", params)["c"]
    offset = (max(page, 1) - 1) * per_page
    rows = query_all(
        f"""SELECT b.id, b.title, b.isbn, b.publisher, b.publish_year, b.price,
                   b.total_copies, b.available_copies, b.status, b.summary,
                   c.name AS category_name,
                   (SELECT GROUP_CONCAT(a.name, ' / ') FROM book_author ba
                      JOIN author a ON a.id = ba.author_id WHERE ba.book_id = b.id) AS authors
              FROM book b JOIN category c ON c.id = b.category_id
             WHERE {cond}
             ORDER BY b.id DESC LIMIT ? OFFSET ?""",
        params + [per_page, offset],
    )
    pages = max(1, (total + per_page - 1) // per_page)
    return rows, total, pages


def get_book(book_id):
    row = query_one("SELECT * FROM v_book_detail WHERE id = ?", (book_id,))
    if row is None:
        raise BusinessError("图书不存在或已被删除", code="NOT_FOUND")
    authors = query_all(
        "SELECT a.id, a.name, a.country FROM book_author ba "
        "JOIN author a ON a.id = ba.author_id WHERE ba.book_id = ? ORDER BY ba.seq",
        (book_id,),
    )
    return row, authors


def get_reader(reader_id):
    row = query_one(
        "SELECT r.*, u.username, u.status AS user_status, u.role "
        "FROM reader r JOIN user u ON u.id = r.user_id WHERE r.id = ?",
        (reader_id,),
    )
    if row is None:
        raise BusinessError("读者不存在", code="NOT_FOUND")
    return row


def list_borrows(reader_id=None, status=None, limit=50):
    where, params = ["1=1"], []
    if reader_id is not None:
        where.append("br.reader_id = ?")
        params.append(reader_id)
    if status:
        where.append("br.status = ?")
        params.append(status)
    return query_all(
        f"""SELECT br.*, b.title, b.isbn, r.name AS reader_name, r.card_no,
                   CAST(julianday(date('now','localtime')) - julianday(br.due_date) AS INTEGER) AS overdue_days
              FROM borrow br JOIN book b ON b.id = br.book_id
              JOIN reader r ON r.id = br.reader_id
             WHERE {' AND '.join(where)}
             ORDER BY br.id DESC LIMIT ?""",
        params + [limit],
    )


# ---------------- 图书维护（管理员） ----------------

def _validate_book(data):
    title = (data.get("title") or "").strip()
    isbn = (data.get("isbn") or "").strip()
    if not title:
        raise BusinessError("书名不能为空")
    if len(title) > 120:
        raise BusinessError("书名过长（最多 120 字）")
    if not ISBN_RE.match(isbn):
        raise BusinessError("ISBN 格式不合法（10~17 位数字，可含 - 或 X）")
    try:
        year = int(data.get("publish_year") or 0)
        price = float(data.get("price") or 0)
        total = int(data.get("total_copies") or 0)
        category_id = int(data.get("category_id") or 0)
    except (TypeError, ValueError):
        raise BusinessError("出版年份、价格、馆藏数量必须是数字")
    if not (1900 <= year <= 2100):
        raise BusinessError("出版年份应在 1900~2100 之间")
    if price < 0:
        raise BusinessError("价格不能为负")
    if total < 0:
        raise BusinessError("馆藏数量不能为负")
    if not query_one("SELECT 1 FROM category WHERE id = ?", (category_id,)):
        raise BusinessError("所选类别不存在")
    return {
        "title": title,
        "isbn": isbn,
        "category_id": category_id,
        "publisher": (data.get("publisher") or "").strip(),
        "publish_year": year,
        "price": price,
        "summary": (data.get("summary") or "").strip(),
        "total_copies": total,
        "shelf_location": (data.get("shelf_location") or "").strip(),
        "author_names": [s.strip() for s in (data.get("authors") or "").split("/") if s.strip()],
    }


def _ensure_authors(conn, names):
    ids = []
    for name in names:
        row = conn.execute("SELECT id FROM author WHERE name = ?", (name,)).fetchone()
        if row:
            ids.append(row["id"])
        else:
            cur = conn.execute("INSERT INTO author (name) VALUES (?)", (name,))
            ids.append(cur.lastrowid)
    return ids


def _sync_vector(book_id):
    """业务提交后同步向量；失败不阻塞业务，由 sync_check 对账修复。"""
    row = query_one(
        "SELECT b.id, b.title, b.summary, c.name AS category_name, "
        "(SELECT GROUP_CONCAT(a.name,' / ') FROM book_author ba JOIN author a ON a.id=ba.author_id "
        " WHERE ba.book_id=b.id) AS authors "
        "FROM book b JOIN category c ON c.id=b.category_id WHERE b.id=?", (book_id,)
    )
    if row is None:
        return
    text = vector.build_book_text(row, row["authors"], row["category_name"])
    h = vector.content_hash(text)
    vector.upsert_book(book_id, text)
    with tx() as conn:
        conn.execute(
            "INSERT INTO book_index (book_id, content_hash, indexed_at) VALUES (?,?,datetime('now','localtime')) "
            "ON CONFLICT(book_id) DO UPDATE SET content_hash=excluded.content_hash, indexed_at=excluded.indexed_at",
            (book_id, h),
        )


def create_book(data, operator):
    payload = _validate_book(data)
    with tx() as conn:
        if conn.execute("SELECT 1 FROM book WHERE isbn = ?", (payload["isbn"],)).fetchone():
            raise BusinessError("ISBN 已存在，不能重复录入")
        cur = conn.execute(
            """INSERT INTO book (isbn, title, category_id, publisher, publish_year, price,
                                 summary, total_copies, available_copies, shelf_location)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (payload["isbn"], payload["title"], payload["category_id"], payload["publisher"],
             payload["publish_year"], payload["price"], payload["summary"],
             payload["total_copies"], payload["total_copies"], payload["shelf_location"]),
        )
        book_id = cur.lastrowid
        for seq, aid in enumerate(_ensure_authors(conn, payload["author_names"]), start=1):
            conn.execute("INSERT INTO book_author (book_id, author_id, seq) VALUES (?,?,?)",
                         (book_id, aid, seq))
        _log(conn, operator, "BOOK_CREATE", "book", book_id, payload["title"])
    _sync_vector(book_id)
    return book_id


def update_book(book_id, data, operator):
    payload = _validate_book(data)
    with tx() as conn:
        book = conn.execute("SELECT * FROM book WHERE id = ?", (book_id,)).fetchone()
        if book is None:
            raise BusinessError("图书不存在", code="NOT_FOUND")
        borrowed = book["total_copies"] - book["available_copies"]
        if payload["total_copies"] < borrowed:
            raise BusinessError(f"馆藏数量不能小于当前在借数量（{borrowed} 本）")
        if conn.execute("SELECT 1 FROM book WHERE isbn = ? AND id <> ?",
                        (payload["isbn"], book_id)).fetchone():
            raise BusinessError("ISBN 已被其他图书使用")
        conn.execute(
            """UPDATE book SET isbn=?, title=?, category_id=?, publisher=?, publish_year=?,
                               price=?, summary=?, total_copies=?, available_copies=?,
                               shelf_location=?, updated_at=datetime('now','localtime')
               WHERE id=?""",
            (payload["isbn"], payload["title"], payload["category_id"], payload["publisher"],
             payload["publish_year"], payload["price"], payload["summary"], payload["total_copies"],
             payload["total_copies"] - borrowed, payload["shelf_location"], book_id),
        )
        conn.execute("DELETE FROM book_author WHERE book_id = ?", (book_id,))
        for seq, aid in enumerate(_ensure_authors(conn, payload["author_names"]), start=1):
            conn.execute("INSERT INTO book_author (book_id, author_id, seq) VALUES (?,?,?)",
                         (book_id, aid, seq))
        _log(conn, operator, "BOOK_UPDATE", "book", book_id, payload["title"])
    _sync_vector(book_id)


def toggle_book_status(book_id, operator):
    with tx() as conn:
        row = conn.execute("SELECT status, title FROM book WHERE id = ?", (book_id,)).fetchone()
        if row is None:
            raise BusinessError("图书不存在", code="NOT_FOUND")
        new = "offline" if row["status"] == "available" else "available"
        conn.execute("UPDATE book SET status=?, updated_at=datetime('now','localtime') WHERE id=?",
                     (new, book_id))
        _log(conn, operator, "BOOK_STATUS", "book", book_id, f"{row['title']} -> {new}")
    return new


def delete_book(book_id, operator):
    with tx() as conn:
        book = conn.execute("SELECT * FROM book WHERE id = ?", (book_id,)).fetchone()
        if book is None:
            raise BusinessError("图书不存在", code="NOT_FOUND")
        open_cnt = conn.execute(
            "SELECT COUNT(*) AS c FROM borrow WHERE book_id=? AND status='borrowed'", (book_id,)
        ).fetchone()["c"]
        if open_cnt:
            raise BusinessError(f"该图书还有 {open_cnt} 本未归还，不能删除，可先下架")
        history = conn.execute("SELECT COUNT(*) AS c FROM borrow WHERE book_id=?",
                               (book_id,)).fetchone()["c"]
        if history:
            conn.execute("UPDATE book SET status='offline', updated_at=datetime('now','localtime') "
                         "WHERE id=?", (book_id,))
            _log(conn, operator, "BOOK_OFFLINE", "book", book_id, "存在历史借阅，转为下架")
            return "offline"
        conn.execute("DELETE FROM book_author WHERE book_id=?", (book_id,))
        conn.execute("DELETE FROM book_index WHERE book_id=?", (book_id,))
        conn.execute("DELETE FROM book WHERE id=?", (book_id,))
        _log(conn, operator, "BOOK_DELETE", "book", book_id, book["title"])
    vector.delete_book(book_id)
    return "deleted"


# ---------------- 借还业务 ----------------

def borrow_book(book_id, reader_id, operator_id):
    cfg = current_app.config
    today = _today()
    due = today + timedelta(days=cfg["BORROW_DAYS"])
    with tx() as conn:
        reader = conn.execute(
            "SELECT r.*, u.status AS user_status FROM reader r JOIN user u ON u.id=r.user_id "
            "WHERE r.id=?", (reader_id,)).fetchone()
        if reader is None:
            raise BusinessError("读者不存在", code="NOT_FOUND")
        if reader["user_status"] != "active":
            raise BusinessError("该读者账号已冻结，无法借阅")
        open_cnt = conn.execute(
            "SELECT COUNT(*) AS c FROM borrow WHERE reader_id=? AND status='borrowed'",
            (reader_id,)).fetchone()["c"]
        if open_cnt >= reader["max_borrow"]:
            raise BusinessError(f"已达借阅上限（{reader['max_borrow']} 本），请先归还")
        dup = conn.execute(
            "SELECT 1 FROM borrow WHERE reader_id=? AND book_id=? AND status='borrowed'",
            (reader_id, book_id)).fetchone()
        if dup:
            raise BusinessError("该读者已借阅此书且尚未归还，不能重复借阅")
        cur = conn.execute(
            """UPDATE book SET available_copies = available_copies - 1,
                               updated_at = datetime('now','localtime')
               WHERE id=? AND status='available' AND available_copies > 0""",
            (book_id,))
        if cur.rowcount != 1:
            raise BusinessError("库存不足或图书已下架，借阅失败")
        cur = conn.execute(
            """INSERT INTO borrow (book_id, reader_id, borrow_date, due_date, operator_id)
               VALUES (?,?,?,?,?)""",
            (book_id, reader_id, today.isoformat(), due.isoformat(), operator_id))
        borrow_id = cur.lastrowid
        _log(conn, operator_id, "BORROW", "borrow", borrow_id,
             f"book={book_id}, reader={reader_id}")
    return borrow_id


def return_book(borrow_id, operator_id, reader_id=None):
    cfg = current_app.config
    today = _today()
    with tx() as conn:
        row = conn.execute(
            "SELECT br.*, b.title, b.price FROM borrow br JOIN book b ON b.id=br.book_id "
            "WHERE br.id=?", (borrow_id,)).fetchone()
        if row is None:
            raise BusinessError("借阅记录不存在", code="NOT_FOUND")
        if reader_id is not None and row["reader_id"] != reader_id:
            raise PermissionError_("不能归还他人的借阅记录")
        if row["status"] != "borrowed":
            raise BusinessError("该记录已归还或已标记丢失，不能重复归还")
        due = datetime.strptime(row["due_date"], "%Y-%m-%d").date()
        overdue = max(0, (today - due).days)
        fine = round(overdue * cfg["FINE_PER_DAY"], 2)
        cur = conn.execute(
            "UPDATE borrow SET status='returned', return_date=?, fine=? "
            "WHERE id=? AND status='borrowed'",
            (today.isoformat(), fine, borrow_id))
        if cur.rowcount != 1:
            raise BusinessError("归还失败：记录状态已被其他操作修改")
        conn.execute(
            "UPDATE book SET available_copies = MIN(available_copies + 1, total_copies), "
            "updated_at=datetime('now','localtime') WHERE id=?", (row["book_id"],))
        _log(conn, operator_id, "RETURN", "borrow", borrow_id,
             f"overdue={overdue}d, fine={fine}")
    return {"overdue_days": overdue, "fine": fine}


def renew_book(borrow_id, operator_id, reader_id=None):
    cfg = current_app.config
    today = _today()
    with tx() as conn:
        row = conn.execute("SELECT * FROM borrow WHERE id=?", (borrow_id,)).fetchone()
        if row is None:
            raise BusinessError("借阅记录不存在", code="NOT_FOUND")
        if reader_id is not None and row["reader_id"] != reader_id:
            raise PermissionError_("不能续借他人的借阅记录")
        if row["status"] != "borrowed":
            raise BusinessError("只有未归还的记录才能续借")
        if row["renew_count"] >= cfg["MAX_RENEW"]:
            raise BusinessError(f"续借次数已达上限（{cfg['MAX_RENEW']} 次）")
        due = datetime.strptime(row["due_date"], "%Y-%m-%d").date()
        if due < today:
            raise BusinessError("图书已逾期，不能续借，请先归还并缴纳罚金")
        new_due = due + timedelta(days=cfg["RENEW_DAYS"])
        conn.execute("UPDATE borrow SET due_date=?, renew_count=renew_count+1 WHERE id=?",
                     (new_due.isoformat(), borrow_id))
        _log(conn, operator_id, "RENEW", "borrow", borrow_id, f"due -> {new_due}")
    return new_due


def mark_lost(borrow_id, operator_id):
    cfg = current_app.config
    today = _today()
    with tx() as conn:
        row = conn.execute(
            "SELECT br.*, b.price, b.title FROM borrow br JOIN book b ON b.id=br.book_id "
            "WHERE br.id=?", (borrow_id,)).fetchone()
        if row is None:
            raise BusinessError("借阅记录不存在", code="NOT_FOUND")
        if row["status"] != "borrowed":
            raise BusinessError("只有未归还的记录才能标记丢失")
        due = datetime.strptime(row["due_date"], "%Y-%m-%d").date()
        overdue = max(0, (today - due).days)
        fine = round(row["price"] + overdue * cfg["FINE_PER_DAY"], 2)
        conn.execute("UPDATE borrow SET status='lost', return_date=?, fine=? WHERE id=?",
                     (today.isoformat(), fine, borrow_id))
        conn.execute(
            "UPDATE book SET total_copies = MAX(total_copies - 1, available_copies), "
            "updated_at=datetime('now','localtime') WHERE id=?", (row["book_id"],))
        _log(conn, operator_id, "LOST", "borrow", borrow_id, f"fine={fine}")
    return fine


# ---------------- 统计 ----------------

def stats_summary():
    return {
        "books": query_one("SELECT COUNT(*) AS c FROM book")["c"],
        "copies": query_one("SELECT COALESCE(SUM(total_copies),0) AS c FROM book")["c"],
        "readers": query_one("SELECT COUNT(*) AS c FROM reader")["c"],
        "open_borrows": query_one("SELECT COUNT(*) AS c FROM borrow WHERE status='borrowed'")["c"],
        "overdue": query_one(
            "SELECT COUNT(*) AS c FROM borrow WHERE status='borrowed' AND due_date < date('now','localtime')"
        )["c"],
        "borrow_total": query_one("SELECT COUNT(*) AS c FROM borrow")["c"],
    }


def stats_popular(limit=8):
    return query_all(
        """SELECT b.id, b.title, c.name AS category_name, COUNT(br.id) AS borrow_times
             FROM borrow br
             JOIN book b ON b.id = br.book_id
             JOIN category c ON c.id = b.category_id
            GROUP BY b.id ORDER BY borrow_times DESC, b.id LIMIT ?""", (limit,))


def stats_category():
    return query_all(
        """SELECT c.name,
                  COUNT(DISTINCT b.id)      AS book_kinds,
                  COALESCE(SUM(b.total_copies), 0) AS copies,
                  COUNT(br.id)             AS borrow_times
             FROM category c
             LEFT JOIN book b   ON b.category_id = c.id
             LEFT JOIN borrow br ON br.book_id = b.id
            GROUP BY c.id ORDER BY borrow_times DESC, c.name""")


def stats_readers(limit=8):
    return query_all(
        """SELECT r.id, r.name, r.card_no, r.reader_type,
                  COUNT(br.id) AS borrow_times,
                  SUM(CASE WHEN br.status='borrowed' THEN 1 ELSE 0 END) AS open_count
             FROM reader r LEFT JOIN borrow br ON br.reader_id = r.id
            GROUP BY r.id ORDER BY borrow_times DESC, r.id LIMIT ?""", (limit,))


def stats_overdue():
    return query_all(
        """SELECT br.id, b.title, r.name AS reader_name, r.card_no, br.due_date,
                  CAST(julianday(date('now','localtime')) - julianday(br.due_date) AS INTEGER) AS overdue_days
             FROM borrow br JOIN book b ON b.id=br.book_id JOIN reader r ON r.id=br.reader_id
            WHERE br.status='borrowed' AND br.due_date < date('now','localtime')
            ORDER BY overdue_days DESC""")


def rebuild_index():
    """全量重建向量索引：清空集合后按 book 表重新写入，并刷新 book_index 台账。"""
    import time

    t0 = time.perf_counter()
    vector.reset_collection()
    rows = query_all(
        """SELECT b.id, b.title, b.summary, c.name AS category_name,
                  (SELECT GROUP_CONCAT(a.name,' / ') FROM book_author ba
                     JOIN author a ON a.id=ba.author_id WHERE ba.book_id=b.id) AS authors
             FROM book b JOIN category c ON c.id=b.category_id""")
    indexed = skipped = 0
    for row in rows:
        try:
            text = vector.build_book_text(row, row["authors"], row["category_name"])
            vector.upsert_book(row["id"], text)
            with tx() as conn:
                conn.execute(
                    "INSERT INTO book_index (book_id, content_hash, indexed_at) "
                    "VALUES (?,?,datetime('now','localtime')) "
                    "ON CONFLICT(book_id) DO UPDATE SET content_hash=excluded.content_hash, "
                    "indexed_at=excluded.indexed_at",
                    (row["id"], vector.content_hash(text)))
            indexed += 1
        except Exception:
            skipped += 1
    return {"indexed": indexed, "skipped": skipped,
            "seconds": time.perf_counter() - t0}


def audit_recent(limit=15):
    return query_all(
        """SELECT a.*, u.username FROM audit_log a LEFT JOIN user u ON u.id=a.user_id
            ORDER BY a.id DESC LIMIT ?""", (limit,))
