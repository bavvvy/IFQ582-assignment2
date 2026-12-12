# Purpose: Application form definitions and validation
# Defines form fields and validation rules using Flask-WTF and WTForms

from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileSize
from datetime import date
from wtforms import StringField, PasswordField, SubmitField, SelectField
from wtforms import RadioField, TextAreaField, DateField, SelectMultipleField, BooleanField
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


# Add or edit a collection item (step 23: Admin and Library Staff).
# There is no access level field: only a review decision changes it.
# Field lengths match the Item table in database.sql.
ITEM_TYPES = ['Artwork', 'Cultural artefact', 'Film', 'Language material',
              'Manuscript', 'Oral history', 'Photograph']


class ItemForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(message='Enter a title.'), Length(max=150)])
    description = TextAreaField('Description',
                                validators=[DataRequired(message='Enter a description.'), Length(max=2000)])
    item_type = SelectField('Item type', choices=[('', 'Choose a type')] + [(t, t) for t in ITEM_TYPES],
                            validators=[DataRequired(message='Choose an item type.')])
    creator = StringField('Creator (optional)', validators=[Optional(), Length(max=100)])
    creation_date = StringField('Creation date (optional, e.g. 1971 or c.1958)',
                                validators=[Optional(), Length(max=30)])
    provenance = StringField('Provenance (optional)', validators=[Optional(), Length(max=200)])
    cultural_group = StringField('Cultural group',
                                 validators=[DataRequired(message='Enter the cultural group.'), Length(max=100)])
    cultural_notes = TextAreaField('Cultural notes (optional)', validators=[Optional(), Length(max=2000)])
    access_conditions = StringField('Access conditions (optional)', validators=[Optional(), Length(max=250)])
    labels = SelectMultipleField('Traditional Knowledge labels (optional)', coerce=int)
    image = FileField('Image (optional, PNG or JPEG, up to 2 MB)', validators=[
        FileAllowed(['png', 'jpg', 'jpeg'], 'Upload a PNG or JPEG image.'),
        FileSize(max_size=2 * 1024 * 1024, message='The image must be 2 MB or smaller.')])
    submit = SubmitField('Save item')

    # The file name can be changed, so also check the first bytes of the file
    def validate_image(self, field):
        file = field.data
        if file and getattr(file, 'filename', ''):
            start = file.stream.read(8)
            file.stream.seek(0)
            if not (start.startswith(b'\x89PNG') or start.startswith(b'\xff\xd8\xff')):
                raise ValidationError('The file is not a PNG or JPEG image.')


# Admin confirms an item deletion
class DeleteItemForm(FlaskForm):
    confirm = BooleanField('I understand this item and its history will be permanently deleted.',
                           validators=[DataRequired(message='Tick the box to confirm.')])
    submit = SubmitField('Delete item')


# Capture and validate information submitted by a user requesting access to an item
class AccessRequestForm(FlaskForm):
    purpose = TextAreaField('Purpose of request', validators=[DataRequired(), Length(max=1000)])
    # Task 28: max 20 to match AccessRequest.contactPhone VARCHAR(20) in database.sql
    contact_phone = StringField('Contact phone', validators=[Optional(), Length(max=20, message='Use 20 characters or fewer.')])
    preferred_date = DateField('Preferred viewing date', validators=[Optional()])
    submit = SubmitField('Submit request')

    def validate_preferred_date(self, field):
        if field.data and field.data < date.today():
            raise ValidationError(' The preferred viewing date cannot be in the past.')
