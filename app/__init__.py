from flask import Flask, g, render_template

from . import db, security
from .config import Config


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    app.before_request(security.load_logged_in_user)

    from .routes import admin, auth, books

    app.register_blueprint(auth.bp)
    app.register_blueprint(books.bp)
    app.register_blueprint(admin.bp)

    @app.context_processor
    def inject_user():
        return {"current_user": g.get("user")}

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("error.html", code=403,
                               message="无权访问该页面或数据（角色/归属校验未通过）"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", code=404, message="页面或数据不存在"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("error.html", code=500,
                               message="服务端处理失败，事务已回滚，数据未被修改"), 500

    return app
