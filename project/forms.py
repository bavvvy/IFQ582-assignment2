# Purpose: Application form definitions and validation
# Defines form fields and validation rules using Flask-WTF and WTForms

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email
from datetime import date
from wtforms import RadioField, TextAreaField, DateField
from wtforms.validators import Length, Optional, ValidationError

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class LogoutForm(FlaskForm):
    submit = SubmitField('Logout')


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
