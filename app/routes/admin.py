from flask import (Blueprint, flash, g, redirect, render_template, request,
                   url_for)

from ..db import query_all, query_one
from ..security import role_required
from ..services import library

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/")
@role_required("admin")
def dashboard():
    return render_template(
        "admin_stats.html",
        summary=library.stats_summary(),
        popular=library.stats_popular(),
        category=library.stats_category(),
        readers=library.stats_readers(),
        overdue=library.stats_overdue(),
        audit=library.audit_recent(),
    )


@bp.route("/books")
@role_required("admin")
def book_list():
    keyword = (request.args.get("q") or "").strip()
    page = max(1, int(request.args.get("page") or 1))
    rows, total, pages = library.list_books(keyword=keyword, page=page, per_page=10)
    return render_template("admin_books.html", books=rows, total=total,
                           pages=pages, page=page, keyword=keyword)


@bp.route("/books/new", methods=("GET", "POST"))
@role_required("admin")
def book_new():
    if request.method == "POST":
        try:
            book_id = library.create_book(request.form, operator=g.user["id"])
            flash(f"图书录入成功（ID {book_id}），向量索引已同步", "success")
            return redirect(url_for("admin.book_list"))
        except library.BusinessError as exc:
            flash(exc.message, "error")
    return render_template("admin_book_form.html", book=None, authors="",
                           categories=library.list_categories())


@bp.route("/books/<int:book_id>/edit", methods=("GET", "POST"))
@role_required("admin")
def book_edit(book_id):
    try:
        book, author_rows = library.get_book(book_id)
    except library.BusinessError as exc:
        flash(exc.message, "error")
        return redirect(url_for("admin.book_list"))
    if request.method == "POST":
        try:
            library.update_book(book_id, request.form, operator=g.user["id"])
            flash("图书信息已更新，向量索引已重新同步", "success")
            return redirect(url_for("admin.book_list"))
        except library.BusinessError as exc:
            flash(exc.message, "error")
    authors = " / ".join(a["name"] for a in author_rows)
    return render_template("admin_book_form.html", book=book, authors=authors,
                           categories=library.list_categories())


@bp.route("/books/<int:book_id>/delete", methods=("POST",))
@role_required("admin")
def book_delete(book_id):
    try:
        result = library.delete_book(book_id, operator=g.user["id"])
        if result == "deleted":
            flash("图书已删除，向量索引同步移除", "success")
        else:
            flash("该图书存在历史借阅记录，已转为下架（保留流水，保证数据可追溯）", "info")
    except library.BusinessError as exc:
        flash(exc.message, "error")
    return redirect(url_for("admin.book_list"))


@bp.route("/books/<int:book_id>/toggle", methods=("POST",))
@role_required("admin")
def book_toggle(book_id):
    try:
        new = library.toggle_book_status(book_id, operator=g.user["id"])
        flash("状态已切换为：" + ("在架" if new == "available" else "下架"), "success")
    except library.BusinessError as exc:
        flash(exc.message, "error")
    return redirect(request.referrer or url_for("admin.book_list"))


@bp.route("/borrow", methods=("GET", "POST"))
@role_required("admin")
def borrow_new():
    if request.method == "POST":
        card_no = (request.form.get("card_no") or "").strip()
        book_id = request.form.get("book_id") or ""
        reader = query_one("SELECT id FROM reader WHERE card_no = ?", (card_no,))
        try:
            if reader is None:
                raise library.BusinessError("读者证号不存在")
            if not str(book_id).isdigit():
                raise library.BusinessError("请选择要借出的图书")
            bid = library.borrow_book(int(book_id), reader["id"], operator_id=g.user["id"])
            flash(f"借书成功，借阅记录 #{bid}", "success")
            return redirect(url_for("admin.borrow_list"))
        except library.BusinessError as exc:
            flash(exc.message, "error")
    books, _, _ = library.list_books(only_available=True, per_page=200)
    return render_template("admin_borrow_form.html", books=books)


@bp.route("/borrows")
@role_required("admin")
def borrow_list():
    status = request.args.get("status") or ""
    rows = library.list_borrows(status=status or None, limit=200)
    return render_template("admin_borrows.html", borrows=rows, status=status)


@bp.route("/lost/<int:borrow_id>", methods=("POST",))
@role_required("admin")
def mark_lost(borrow_id):
    try:
        fine = library.mark_lost(borrow_id, operator_id=g.user["id"])
        flash(f"已标记丢失，赔偿金额 {fine:.2f} 元，馆藏总数已同步扣减", "success")
    except library.BusinessError as exc:
        flash(exc.message, "error")
    return redirect(request.referrer or url_for("admin.borrow_list"))


@bp.route("/readers")
@role_required("admin")
def reader_list():
    rows = query_all(
        """SELECT r.*, u.username, u.status AS user_status,
                  (SELECT COUNT(*) FROM borrow b WHERE b.reader_id=r.id AND b.status='borrowed') AS open_count
             FROM reader r JOIN user u ON u.id=r.user_id ORDER BY r.id""")
    return render_template("admin_readers.html", readers=rows)


@bp.route("/readers/<int:reader_id>/freeze", methods=("POST",))
@role_required("admin")
def freeze_reader(reader_id):
    with library.tx() as conn:
        row = conn.execute(
            "SELECT r.user_id, u.status, r.name FROM reader r JOIN user u ON u.id=r.user_id "
            "WHERE r.id=?", (reader_id,)).fetchone()
        if row is None:
            flash("读者不存在", "error")
            return redirect(url_for("admin.reader_list"))
        new = "frozen" if row["status"] == "active" else "active"
        conn.execute("UPDATE user SET status=? WHERE id=?", (new, row["user_id"]))
        library._log(conn, g.user["id"], "READER_STATUS", "reader", reader_id, new)
    flash(f"读者 {row['name']} 已{'冻结' if new == 'frozen' else '恢复'}，借阅权限同步生效", "success")
    return redirect(url_for("admin.reader_list"))


@bp.route("/sync", methods=("POST",))
@role_required("admin")
def sync_index():
    result = library.rebuild_index()
    flash(f"向量索引重建完成：{result['indexed']} 本，跳过 {result['skipped']} 本，"
          f"耗时 {result['seconds']:.1f} 秒", "success")
    return redirect(url_for("admin.dashboard"))


@bp.route("/audit")
@role_required("admin")
def audit():
    return render_template("admin_audit.html", rows=library.audit_recent(limit=200))
