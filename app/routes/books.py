import time

from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, url_for)

from .. import vector
from ..db import query_all, query_one
from ..security import current_reader_id, login_required
from ..services import library

bp = Blueprint("books", __name__)


@bp.route("/")
def index():
    return redirect(url_for("books.book_list"))


@bp.route("/books")
@login_required
def book_list():
    keyword = (request.args.get("q") or "").strip()
    category_id = request.args.get("category_id") or ""
    only_available = request.args.get("available") == "1"
    page = max(1, int(request.args.get("page") or 1))
    rows, total, pages = library.list_books(
        keyword=keyword,
        category_id=int(category_id) if category_id.isdigit() else None,
        only_available=only_available,
        page=page,
    )
    return render_template(
        "books.html", books=rows, total=total, pages=pages, page=page,
        keyword=keyword, category_id=category_id, only_available=only_available,
        categories=library.list_categories(),
    )


@bp.route("/books/<int:book_id>")
@login_required
def book_detail(book_id):
    try:
        book, authors = library.get_book(book_id)
    except library.BusinessError as exc:
        flash(exc.message, "error")
        return redirect(url_for("books.book_list"))

    similar = []
    vec = vector.get_embedding(book_id)
    if vec is not None:
        pairs = [p for p in vector.similar_by_vector(vec, top_k=8) if p[0] != book_id][:4]
        ids = [p[0] for p in pairs]
        if ids:
            placeholders = ",".join("?" * len(ids))
            rows = query_all(
                f"""SELECT b.id, b.title, b.status, b.available_copies,
                           c.name AS category_name,
                           (SELECT GROUP_CONCAT(a.name,' / ') FROM book_author ba
                              JOIN author a ON a.id=ba.author_id WHERE ba.book_id=b.id) AS authors
                      FROM book b JOIN category c ON c.id=b.category_id
                     WHERE b.id IN ({placeholders})""", ids)
            by_id = {r["id"]: r for r in rows}
            for bid, dist in pairs:
                if bid in by_id:
                    similar.append({"book": by_id[bid], "distance": dist,
                                    "cosine": 1 - dist ** 2 / 2})
    my_open = query_one(
        "SELECT COUNT(*) AS c FROM borrow WHERE book_id=? AND status='borrowed'", (book_id,)
    )["c"]
    return render_template("book_detail.html", book=book, authors=authors,
                           similar=similar, my_open=my_open)


@bp.route("/search")
@login_required
def semantic_search():
    q = (request.args.get("q") or "").strip()
    category_id = request.args.get("category_id") or ""
    only_available = request.args.get("available") == "1"
    top_k = int(request.args.get("top_k") or current_app.config["SEARCH_TOP_K"])
    results, elapsed, error = [], None, None
    if q:
        t0 = time.perf_counter()
        try:
            pairs = vector.search(q, top_k=top_k)
        except Exception as exc:  # 模型或索引不可用时给出可读提示
            pairs, error = [], f"语义检索不可用：{exc}"
        elapsed = (time.perf_counter() - t0) * 1000
        if pairs:
            ids = [p[0] for p in pairs]
            placeholders = ",".join("?" * len(ids))
            rows = query_all(
                f"""SELECT b.id, b.isbn, b.title, b.price, b.total_copies, b.available_copies,
                           b.status, b.summary, c.id AS category_id, c.name AS category_name,
                           (SELECT GROUP_CONCAT(a.name,' / ') FROM book_author ba
                              JOIN author a ON a.id=ba.author_id WHERE ba.book_id=b.id) AS authors
                      FROM book b JOIN category c ON c.id=b.category_id
                     WHERE b.id IN ({placeholders})""", ids)
            by_id = {r["id"]: r for r in rows}
            for bid, dist in pairs:
                row = by_id.get(bid)
                if row is None:      # 图书已删除但向量未清，跳过（一致性兜底）
                    continue
                if category_id and str(row["category_id"]) != category_id:
                    continue
                if only_available and (row["status"] != "available" or row["available_copies"] <= 0):
                    continue
                results.append({"book": row, "distance": dist, "cosine": 1 - dist ** 2 / 2})
        elif not error:
            error = "向量索引为空，请先执行 python scripts/build_index.py 构建索引。"
    return render_template(
        "search.html", q=q, results=results, elapsed=elapsed, error=error,
        categories=library.list_categories(), category_id=category_id,
        only_available=only_available, top_k=top_k,
    )


@bp.route("/my/borrows")
@login_required
def my_borrows():
    reader_id = current_reader_id()
    if reader_id is None:
        flash("管理员账号没有读者档案，请在管理台查看全部借阅记录", "info")
        return redirect(url_for("admin.borrow_list"))
    rows = library.list_borrows(reader_id=reader_id, limit=100)
    open_count = sum(1 for r in rows if r["status"] == "borrowed")
    overdue_count = sum(1 for r in rows if r["status"] == "borrowed" and r["overdue_days"] > 0)
    return render_template("my_borrows.html", borrows=rows, total_count=len(rows),
                           open_count=open_count, overdue_count=overdue_count)


@bp.route("/borrow/<int:book_id>", methods=("POST",))
@login_required
def borrow(book_id):
    reader_id = current_reader_id()
    if reader_id is None:
        flash("管理员请在管理台代为办理借书", "warning")
        return redirect(url_for("admin.borrow_new"))
    try:
        bid = library.borrow_book(book_id, reader_id, operator_id=current_reader_id_user())
        flash(f"借阅成功，借阅记录 #{bid}，应还日期 {library.list_borrows(reader_id)[0]['due_date']}", "success")
    except library.BusinessError as exc:
        flash(exc.message, "error")
    return redirect(request.referrer or url_for("books.book_list"))


@bp.route("/return/<int:borrow_id>", methods=("POST",))
@login_required
def return_book(borrow_id):
    reader_id = current_reader_id()
    try:
        result = library.return_book(borrow_id, operator_id=current_reader_id_user(),
                                     reader_id=reader_id)
        msg = "归还成功"
        if result["fine"]:
            msg += f"，逾期 {result['overdue_days']} 天，罚金 {result['fine']:.2f} 元"
        flash(msg, "success")
    except library.BusinessError as exc:
        flash(exc.message, "error")
    return redirect(request.referrer or url_for("books.my_borrows"))


@bp.route("/renew/<int:borrow_id>", methods=("POST",))
@login_required
def renew(borrow_id):
    reader_id = current_reader_id()
    try:
        new_due = library.renew_book(borrow_id, operator_id=current_reader_id_user(),
                                     reader_id=reader_id)
        flash(f"续借成功，新的应还日期：{new_due.isoformat()}", "success")
    except library.BusinessError as exc:
        flash(exc.message, "error")
    return redirect(request.referrer or url_for("books.my_borrows"))


def current_reader_id_user():
    from flask import g

    return g.user["id"]
