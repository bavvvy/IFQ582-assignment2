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
    submit = SubmitField("Save Changes")


# Approve or Reject an item's open review (Admin and Community Reviewer)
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


# Start a review of an item without an access request
class StartReviewForm(FlaskForm):
    submit = SubmitField('Start a review')


# A comment on an item's open review
class CommentForm(FlaskForm):
    comment_text = TextAreaField('Comment',
                                 validators=[DataRequired(message='Write a comment.'), Length(min=3, max=1000)])
    proposed_change = StringField('Proposed change (optional)', validators=[Optional(), Length(max=250)])
    recommendation = SelectField('Recommendation (optional)',
                                 choices=[('', 'No recommendation'), ('Approved', 'Approve'), ('Rejected', 'Reject')])
    submit = SubmitField('Add comment')


# Cultural metadata that a Community Reviewer may change
class MetadataForm(FlaskForm):
    cultural_group = StringField('Cultural group',
                                 validators=[DataRequired(message='Enter the cultural group.'), Length(max=100)])
    cultural_notes = TextAreaField('Cultural notes (optional)', validators=[Optional(), Length(max=2000)])
    access_conditions = StringField('Access conditions (optional)', validators=[Optional(), Length(max=250)])
    labels = SelectMultipleField('Traditional Knowledge labels', coerce=int)
    submit = SubmitField('Save cultural metadata')


# Catalogue search and filters on the Home page (step 20, HOME-02 to HOME-05).
# Sent with GET, so it has no CSRF token; the drop-down choices are filled
# in by the view from the database. A value that is not in the list is
# refused with "Not a valid choice".
ACCESS_LEVEL_CHOICES = [('', 'All access levels'), ('Public', 'Public'),
                        ('Restricted', 'Restricted'), ('Under Review', 'Under Review')]


class SearchForm(FlaskForm):
    class Meta:
        csrf = False

    keyword = StringField('Keyword', validators=[Optional(), Length(max=100, message='Use 100 characters or fewer.')])
    item_type = SelectField('Category', default='', choices=[('', 'All categories')])
    cultural_group = SelectField('Cultural group', default='', choices=[('', 'All cultural groups')])
    access_level = SelectField('Access level', default='', choices=ACCESS_LEVEL_CHOICES)


# Capture and validate information submitted by a user requesting access to an item
class AccessRequestForm(FlaskForm):
    purpose = TextAreaField('Purpose of request', validators=[DataRequired(), Length(max=1000)])
    contact_phone = StringField('Contact phone', validators=[Optional(), Length(max=30)])
    preferred_date = DateField('Preferred viewing date', validators=[Optional()])
    submit = SubmitField('Submit request')

    def validate_preferred_date(self, field):
        if field.data and field.data < date.today():
            raise ValidationError(' The preferred viewing date cannot be in the past.')
