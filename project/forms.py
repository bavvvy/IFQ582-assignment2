# Purpose: Application form definitions and validation
# Defines form fields and validation rules using Flask-WTF and WTForms

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Optional

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class LogoutForm(FlaskForm):
    submit = SubmitField('Logout')

class RegisterForm(FlaskForm):
    fullName = StringField("Your Full Name", validators = [DataRequired(), Length(max=100)])
    password = PasswordField("Password", validators = [DataRequired(), Length(min=8)])
    confirmPassword = PasswordField("Confirm Password", validators = [DataRequired(), EqualTo('password')])
    email = StringField("Email", validators = [DataRequired(), Email(), Length(max=120)])
    submit = SubmitField("Create Account")

class UserAdministrationForm(FlaskForm):
    role = SelectField("User Role", choices = [('Admin', 'Admin'), ('Community Reviewer', 'Community Reviewer'), ('Library Staff', 'Library Staff'), ('Public User', 'Public User')], validators = [DataRequired()])
    community = StringField("Community", validators = [Optional(), Length(max=100)])
    submit = SubmitField("Update Account")


