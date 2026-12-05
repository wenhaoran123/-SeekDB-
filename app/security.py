"""登录、密码、会话与权限装饰器。"""
import functools
import hashlib
import hmac
import os

from flask import abort, flash, g, redirect, request, session, url_for

PBKDF2_ROUNDS = 120_000


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or os.urandom(8).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), PBKDF2_ROUNDS)
    return f"pbkdf2${PBKDF2_ROUNDS}${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, rounds, salt, digest = stored.split("$")
        if algo != "pbkdf2":
            return False
        calc = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), salt.encode(), int(rounds)
        ).hex()
        return hmac.compare_digest(calc, digest)
    except (ValueError, AttributeError):
        return False


def load_logged_in_user():
    uid = session.get("uid")
    if uid is None:
        g.user = None
        return
    from .db import query_one

    g.user = query_one(
        "SELECT id, username, role, display_name, status FROM user WHERE id = ?",
        (uid,),
    )
    if g.user is not None and g.user["status"] != "active":
        session.clear()
        g.user = None


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("请先登录", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def role_required(*roles):
    def decorator(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("auth.login", next=request.path))
            if g.user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


def current_reader_id():
    """管理员没有读者档案，返回 None。"""
    from .db import query_one

    if g.user is None:
        return None
    row = query_one("SELECT id FROM reader WHERE user_id = ?", (g.user["id"],))
    return row["id"] if row else None
