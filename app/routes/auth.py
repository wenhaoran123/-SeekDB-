from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from ..db import query_one
from ..security import verify_password

bp = Blueprint("auth", __name__)


def _safe_next(target):
    if not target:
        return None
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc:
        return None
    return target if target.startswith("/") else None


@bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        row = query_one("SELECT * FROM user WHERE username = ?", (username,))
        if row is None or not verify_password(password, row["password_hash"]):
            flash("用户名或密码错误", "error")
        elif row["status"] != "active":
            flash("账号已被冻结，请联系管理员", "error")
        else:
            session.clear()
            session["uid"] = row["id"]
            session.permanent = True
            target = _safe_next(request.args.get("next"))
            return redirect(target or url_for("books.index"))
    return render_template("login.html")


@bp.route("/logout", methods=("POST",))
def logout():
    session.clear()
    flash("已退出登录", "info")
    return redirect(url_for("auth.login"))
