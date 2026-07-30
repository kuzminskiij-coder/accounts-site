from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional

from app.models import ROLES


class LoginForm(FlaskForm):
    username = StringField("Логин", validators=[DataRequired(), Length(max=80)])
    password = PasswordField("Пароль", validators=[DataRequired()])
    remember = BooleanField("Запомнить меня")
    submit = SubmitField("Войти")


class AccountForm(FlaskForm):
    login = StringField("Логин", validators=[Optional(), Length(max=255)])
    password = StringField("Пароль", validators=[Optional(), Length(max=255)])
    email = StringField("Email", validators=[Optional(), Length(max=255)])
    status = StringField("Статус", validators=[Optional(), Length(max=100)])
    note = TextAreaField("Примечание", validators=[Optional()])
    external_id = StringField("Внешний ID", validators=[Optional(), Length(max=255)])
    submit = SubmitField("Сохранить")


class UserForm(FlaskForm):
    username = StringField("Логин", validators=[DataRequired(), Length(max=80)])
    password = PasswordField("Пароль", validators=[Optional(), Length(min=6, max=128)])
    role = SelectField("Роль", choices=[(r, r.title()) for r in ROLES])
    is_active_user = BooleanField("Активен", default=True)
    submit = SubmitField("Сохранить")


class SheetForm(FlaskForm):
    spreadsheet_id = StringField("Spreadsheet ID", validators=[Optional(), Length(max=255)])
    submit = SubmitField("Сохранить")
