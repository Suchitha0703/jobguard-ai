import os
import sqlite3

from flask import Flask, jsonify, render_template, request
from flask_wtf.csrf import CSRFProtect

from database.db import get_recent, get_stats, init_db, save_analysis
from detection.pipeline import FIELD_LIMITS, analyze_posting

csrf = CSRFProtect()

CSP = (
    "default-src 'self'; "
    "script-src 'self' https://cdn.jsdelivr.net; "
    "style-src 'self' https://cdn.jsdelivr.net; "
    "img-src 'self' data:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object("config.Config")
    if test_config:
        app.config.update(test_config)

    csrf.init_app(app)
    init_db(app.config["DATABASE"])

    @app.after_request
    def set_security_headers(response):
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.route("/")
    def index():
        return render_template("index.html", form={}, errors=[])

    @app.route("/analyze", methods=["POST"])
    def analyze():
        form = {field: request.form.get(field, "") for field in FIELD_LIMITS}
        result = analyze_posting(form)
        if not result["ok"]:
            return render_template("index.html", form=form, errors=result["errors"]), 400

        save_warning = None
        try:
            save_analysis(app.config["DATABASE"], result)
        except sqlite3.Error:
            app.logger.error("Could not save analysis to history.")
            save_warning = "The result could not be saved to your history."
        return render_template("result.html", r=result, save_warning=save_warning)

    @app.route("/api/stats")
    def api_stats():
        return jsonify(get_stats(app.config["DATABASE"]))
    @app.route("/dashboard")
    def dashboard():
        db_path = app.config["DATABASE"]
        return render_template("dashboard.html", stats=get_stats(db_path), recent=get_recent(db_path, 20))

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="127.0.0.1", port=5000, debug=os.getenv("FLASK_DEBUG") == "1")

