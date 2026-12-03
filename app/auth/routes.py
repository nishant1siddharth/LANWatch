"""
app/auth/routes.py – authentication blueprint.
"""
from datetime import datetime, timezone

from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import db
from app.models import User

from .forms import ConsentForm, LoginForm, RegisterForm

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


# ── User loader (required by Flask-Login) ─────────────────────────────────────

from app.extensions import login_manager  # noqa: E402


@login_manager.user_loader
def load_user(user_id: str):  # type: ignore[return]
    return db.session.get(User, int(user_id))


# ── Routes ────────────────────────────────────────────────────────────────────

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash("Username already taken.", "danger")
            return render_template("auth/register.html", form=form)
        if User.query.filter_by(email=form.email.data).first():
            flash("Email already registered.", "danger")
            return render_template("auth/register.html", form=form)
        is_first = User.query.count() == 0
        user = User(
            username=form.username.data,
            email=form.email.data,
            is_admin=is_first,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash("Account created! Please log in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash("Invalid username or password.", "danger")
            return render_template("auth/login.html", form=form)
        login_user(user, remember=form.remember.data)
        # Redirect to consent if not yet given
        if not user.consent_given:
            return redirect(url_for("auth.consent"))
        return redirect(url_for("dashboard.index"))
    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/consent", methods=["GET", "POST"])
@login_required
def consent():
    if current_user.consent_given:
        return redirect(url_for("dashboard.index"))
    form = ConsentForm()
    if form.validate_on_submit():
        current_user.consent_given = True
        current_user.consent_at = datetime.now(timezone.utc)
        db.session.commit()
        flash("Consent recorded. Welcome to LANWatch!", "success")
        return redirect(url_for("dashboard.index"))
    return render_template("auth/consent.html", form=form)
