"""
app/auth/forms.py – WTForms for authentication.
"""
from flask_wtf import FlaskForm
from wtforms import BooleanField, EmailField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length


class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(3, 64)])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Remember me")
    submit = SubmitField("Sign In")


class RegisterForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(3, 64)])
    email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(min=8, message="At least 8 characters")],
    )
    confirm = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match")],
    )
    submit = SubmitField("Register")


class ConsentForm(FlaskForm):
    confirm = BooleanField(
        "I confirm that I am authorized to scan this network and I accept responsibility "
        "for ensuring legal and ethical use of LANWatch.",
        validators=[DataRequired(message="You must accept to continue.")],
    )
    submit = SubmitField("I Agree – Enter LANWatch")
