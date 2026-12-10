# Purpose: Application form definitions and validation
# Defines form fields and validation rules using Flask-WTF and WTForms

from flask_wtf import FlaskForm
from datetime import date
from wtforms import StringField, PasswordField, SubmitField, SelectField
from wtforms import RadioField, TextAreaField, DateField, SelectMultipleField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Optional, ValidationError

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


# Step 15: Approve or Reject an item's open review (Admin and Community Reviewer)
class DecisionForm(FlaskForm):
    decision = RadioField('Decision', choices=[('Approved', 'Approve'), ('Rejected', 'Reject')],
                          validators=[DataRequired(message='Choose Approve or Reject.')])
    rationale = TextAreaField('Reason for the decision',
                              validators=[DataRequired(message='Give a reason for the decision.'),
                                          Length(min=10, max=1000)])
    conditions = StringField('Access conditions (optional)', validators=[Optional(), Length(max=250)])
    valid_until = DateField('Valid until (optional)', validators=[Optional()])
    submit = SubmitField('Record decision')

    def validate_valid_until(self, field):
        if field.data and field.data <= date.today():
            raise ValidationError('Choose a date in the future.')


# Step 15: start a review of an item without an access request
class StartReviewForm(FlaskForm):
    submit = SubmitField('Start a review')


# Step 15B: a comment on an item's open review (ASSESS-04)
class CommentForm(FlaskForm):
    comment_text = TextAreaField('Comment',
                                 validators=[DataRequired(message='Write a comment.'), Length(min=3, max=1000)])
    proposed_change = StringField('Proposed change (optional)', validators=[Optional(), Length(max=250)])
    recommendation = SelectField('Recommendation (optional)',
                                 choices=[('', 'No recommendation'), ('Approved', 'Approve'), ('Rejected', 'Reject')])
    submit = SubmitField('Add comment')


# Step 15B: cultural metadata that a Community Reviewer may change (ACCESS-07)
class MetadataForm(FlaskForm):
    cultural_group = StringField('Cultural group',
                                 validators=[DataRequired(message='Enter the cultural group.'), Length(max=100)])
    cultural_notes = TextAreaField('Cultural notes (optional)', validators=[Optional(), Length(max=2000)])
    access_conditions = StringField('Access conditions (optional)', validators=[Optional(), Length(max=250)])
    labels = SelectMultipleField('Traditional Knowledge labels', coerce=int)
    submit = SubmitField('Save cultural metadata')
