import json
import os
from pathlib import Path

from flask import (Flask, abort, flash, redirect, render_template, request,
                   send_from_directory, url_for)
from flask_login import LoginManager, current_user, login_required, login_user, logout_user
from flask_wtf.csrf import CSRFError

from analysis.config import OUT_ANIM, OUT_STATIC, OUT_TABLES
from analysis.pipeline import run_pipeline
from forms import LogoutForm, RunForm, SignInForm, SignUpForm
from models import User, db

login_manager = LoginManager()


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    Path(app.instance_path).mkdir(exist_ok=True)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or "CHANGE-ME-dev-only"
    if app.config["SECRET_KEY"].startswith("CHANGE-ME") and not app.debug:
        app.logger.warning("SECRET_KEY not set: using a development placeholder. See .env.example.")
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(app.instance_path, "accounts.db")
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["WTF_CSRF_TIME_LIMIT"] = 3600
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "signin"
    login_manager.login_message = "Please sign in to open that page."
    login_manager.login_message_category = "warning"
    with app.app_context():
        db.create_all()          # empty accounts table for a fresh evaluator

    @login_manager.user_loader
    def load_user(uid):
        try:
            return db.session.get(User, int(uid))
        except (TypeError, ValueError):
            return None

    def results():
        f = OUT_TABLES / "results.json"
        return json.loads(f.read_text()) if f.exists() else None

    @app.route("/")
    def home():
        return render_template("home.html")

    @app.route("/about")
    def about():
        return render_template("about.html")

    @app.route("/signup", methods=["GET", "POST"])
    def signup():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))
        form = SignUpForm()
        if form.validate_on_submit():
            u = User(name=form.name.data.strip(), email=form.email.data.strip().lower())
            u.set_password(form.password.data)
            db.session.add(u)
            db.session.commit()
            flash("Account created. You can sign in now.", "success")
            return redirect(url_for("signin"))
        return render_template("signup.html", form=form)

    @app.route("/signin", methods=["GET", "POST"])
    def signin():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))
        form = SignInForm()
        if form.validate_on_submit():
            u = User.query.filter_by(email=form.email.data.strip().lower()).first()
            if u and u.check_password(form.password.data):
                login_user(u)
                nxt = request.args.get("next", "")
                return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("dashboard"))
            flash("Wrong email or password.", "danger")
        return render_template("signin.html", form=form)

    @app.route("/signout", methods=["POST"])
    def signout():
        form = LogoutForm()
        if form.validate_on_submit():
            logout_user()
            flash("You have been signed out.", "success")
        else:
            flash("Your sign-out request expired. Please try again.", "warning")
        return redirect(url_for("home"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        return render_template("dashboard.html", r=results(), run_form=RunForm(), logout_form=LogoutForm())

    @app.route("/run", methods=["POST"])
    @login_required
    def run():
        form = RunForm()
        if form.validate_on_submit():
            try:
                run_pipeline()
                flash("Analysis regenerated.", "success")
            except FileNotFoundError:
                flash("Dataset files are missing from data/original/. See README.", "danger")
            except Exception as e:                       # keep the user off an error page
                app.logger.exception("pipeline failed")
                flash(f"The analysis could not finish ({type(e).__name__}).", "danger")
        else:
            flash("Request expired. Please press Run Analysis again.", "warning")
        return redirect(url_for("dashboard"))

    @app.route("/dataset")
    @login_required
    def dataset():
        return render_template("dataset.html", r=results(), logout_form=LogoutForm())

    # Protected research outputs (graphs, animations, tables).
    @app.route("/outputs/<kind>/<path:name>")
    @login_required
    def outputs(kind, name):
        folder = {"static": OUT_STATIC, "animations": OUT_ANIM, "tables": OUT_TABLES}.get(kind)
        if folder is None:
            abort(404)
        return send_from_directory(folder, name)

    @app.context_processor
    def inject():
        return {"logout_form": LogoutForm()}

    @app.errorhandler(CSRFError)
    def csrf_error(e):
        flash("Your form expired. Please try again.", "warning")
        return redirect(request.referrer or url_for("home"))

    @app.errorhandler(404)
    def nf(e):
        return render_template("error.html", code=404, msg="That page does not exist."), 404

    @app.errorhandler(500)
    def err(e):
        return render_template("error.html", code=500, msg="Something went wrong on our side."), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=False)
