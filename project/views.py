# Purpose: Application routing and request handling
# Connects user requests, database operations, forms and HTML templates

from flask import Blueprint, render_template, request, session, abort, redirect, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from .models import get_items, get_item, get_item_labels, get_user_by_email, create_user, get_users
from .forms import LoginForm, LogoutForm, RegisterForm, UserAdministrationForm
from .wrappers import login_required

from flask import flash
from .models import (get_open_assessments, get_open_assessment, open_assessment,
                     record_decision, get_all_requests)
from .forms import DecisionForm, StartReviewForm
from .wrappers import role_required

# Step 15: who may use Item Assessment (User Permissions sheet)
ASSESSMENT_ROLES = ('Admin', 'Community Reviewer', 'Library Staff')
DECISION_ROLES = ('Admin', 'Community Reviewer')

# Step 15 part B
from .models import get_assessment_comments, add_assessment_comment, get_decision_history, get_labels, update_cultural_metadata, update_user_role, get_user_by_id, count_admins
from .forms import CommentForm, MetadataForm
COMMENT_ROLES = ('Admin', 'Community Reviewer', 'Library Staff')
METADATA_ROLES = ('Admin', 'Community Reviewer')

bp = Blueprint('main', __name__)

@bp.route('/login/', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    error = None

    if form.validate_on_submit():
        email = form.email.data
        password = form.password.data
        user = get_user_by_email(email)

        if user is not None and check_password_hash(user['passwordHash'], password):
            session.clear()
            session['userId'] = user['userId']
            session['fullName'] = user['fullName']
            session['role'] = user['role']

            return redirect(url_for('main.home'))

        error = 'Invalid email or password. Please try again.'

    return render_template('loginPage.html', form=form, error=error)


@bp.route('/register/', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    error = None

    if form.validate_on_submit():
        full_name = form.fullName.data.strip()
        email = form.email.data.strip().lower()
        password = form.password.data

        user = get_user_by_email(email)
    
        if user is not None:
            error = 'This email is already register'
        else: 
            password_hash = generate_password_hash(password)

            create_user(full_name, email, password_hash)

            flash('Account created successfully. Please log in.', 'success')
            return redirect(url_for('main.login'))

    return render_template('registerPage.html', form=form, error=error)


@bp.route('/admin/users/')
@login_required
@role_required('Admin')
def user_administration():
    users = get_users()

    forms = {}

    for user in users:
        forms[user['userId']] = UserAdministrationForm(
            data={'role': user['role']}
        )
    return render_template('userAdministrationPage.html', forms=forms, users=users)


@bp.route('/role/<int:user_id>/', methods=['POST'])
@login_required
@role_required('Admin')
def role(user_id):
    form = UserAdministrationForm()

    if form.validate_on_submit():
        user = get_user_by_id(user_id)
        if user is None:
            abort(404)
        new_role = form.role.data
        current_role = user['role']
        total = count_admins()

        if current_role == "Admin" and new_role != "Admin" and total == 1:
            flash('Cannot remove the last administrator.', 'warning')
            return redirect(url_for('main.user_administration'))
     
        update_user_role(user_id, new_role)

        flash('Role updated successfully.', 'success')
        return redirect(url_for('main.user_administration'))

    abort(400)


@bp.route('/logout/', methods=['POST'])
@login_required
def logout():
    form = LogoutForm()

    if form.validate_on_submit():
        session.clear()
        return redirect(url_for('main.login'))

    abort(400)

@bp.route('/')
@login_required
def home():
    items = get_items()
    public_items = [item for item in items if item['accessLevel'] == 'Public']
    return render_template('landingPage.html', items=public_items)


@bp.route('/item-details/<int:item_id>/')
@login_required
def item_details(item_id):
    item = get_item(item_id)

    if item is None or item['accessLevel'] != 'Public':
        abort(404)

    labels = get_item_labels(item_id)
 
    return render_template('itemDetailsPage.html', item=item, labels=labels)


# ---------------------------------------------------------------- step 15: item assessment

# Review queue: items under review (oldest first) and all other items
@bp.route('/item-assessment/')
@login_required
@role_required(*ASSESSMENT_ROLES)
def item_assessment():
    assessments = get_open_assessments()
    under_review = {a['itemId'] for a in assessments}
    other_items = [item for item in get_items() if item['itemId'] not in under_review]
    return render_template('assessmentQueue.html', assessments=assessments,
                           other_items=other_items, start_form=StartReviewForm())


# Shows the review page for one item. Used by the GET route and when a
# submitted decision form has errors (so the errors can be shown).
def render_review(item_id, decision_form, status=200, comment_form=None, metadata_form=None):
    item = get_item(item_id)
    if item is None:
        abort(404)
    labels = get_item_labels(item_id)
    assessment = get_open_assessment(item_id)
    waiting = []
    comments = []
    if assessment:
        waiting = [r for r in get_all_requests()
                   if r['assessmentId'] == assessment['assessmentId'] and r['status'] == 'Submitted']
        comments = get_assessment_comments(assessment['assessmentId'])
    if comment_form is None:
        comment_form = CommentForm()
    if metadata_form is None:
        metadata_form = MetadataForm(data={
            'cultural_group': item['culturalGroup'],
            'cultural_notes': item['culturalNotes'],
            'access_conditions': item['accessConditions'],
            'labels': [label['labelId'] for label in labels],
        })
    metadata_form.labels.choices = label_choices()
    return render_template('assessmentReview.html', item=item, labels=labels,
                           assessment=assessment, requests=waiting,
                           decision_form=decision_form, start_form=StartReviewForm(),
                           can_decide=session.get('role') in DECISION_ROLES,
                           comments=comments, comment_form=comment_form,
                           history=get_decision_history(item_id),
                           metadata_form=metadata_form,
                           can_comment=session.get('role') in COMMENT_ROLES,
                           can_edit_metadata=session.get('role') in METADATA_ROLES), status


# Options for the Traditional Knowledge labels list
def label_choices():
    return [(label['labelId'], label['labelName']) for label in get_labels()]


# Adds a comment to the item's open review (ASSESS-04)
@bp.route('/item-assessment/<int:item_id>/comment/', methods=['POST'])
@login_required
@role_required(*COMMENT_ROLES)
def add_comment(item_id):
    if get_item(item_id) is None:
        abort(404)
    assessment = get_open_assessment(item_id)
    if assessment is None:
        flash('This item has no open review, so comments cannot be added.', 'warning')
        return redirect(url_for('main.assessment_review', item_id=item_id))
    form = CommentForm()
    if not form.validate_on_submit():
        return render_review(item_id, DecisionForm(), 400, comment_form=form)
    add_assessment_comment(assessment['assessmentId'], session['userId'], session.get('role'),
                           form.comment_text.data, form.proposed_change.data,
                           form.recommendation.data)
    flash('Comment added.', 'success')
    return redirect(url_for('main.assessment_review', item_id=item_id))


# Community Reviewer / Admin update the cultural metadata only (ACCESS-07)
@bp.route('/item-assessment/<int:item_id>/metadata/', methods=['POST'])
@login_required
@role_required(*METADATA_ROLES)
def update_metadata(item_id):
    if get_item(item_id) is None:
        abort(404)
    form = MetadataForm()
    form.labels.choices = label_choices()
    if not form.validate_on_submit():
        return render_review(item_id, DecisionForm(), 400, metadata_form=form)
    assessment = get_open_assessment(item_id)
    update_cultural_metadata(item_id, form.cultural_group.data, form.cultural_notes.data,
                             form.access_conditions.data, form.labels.data, session['userId'],
                             assessment['assessmentId'] if assessment else None)
    flash('Cultural metadata updated.', 'success')
    return redirect(url_for('main.assessment_review', item_id=item_id))


@bp.route('/item-assessment/<int:item_id>/')
@login_required
@role_required(*ASSESSMENT_ROLES)
def assessment_review(item_id):
    return render_review(item_id, DecisionForm())


# Starts a review without an access request (item becomes Under Review)
@bp.route('/item-assessment/<int:item_id>/start/', methods=['POST'])
@login_required
@role_required(*ASSESSMENT_ROLES)
def start_review(item_id):
    form = StartReviewForm()
    if not form.validate_on_submit():
        abort(400)
    if get_item(item_id) is None:
        abort(404)
    reviewer_id = session['userId'] if session.get('role') == 'Community Reviewer' else None
    open_assessment(item_id, reviewer_id)
    flash('Review started. The item is now Under Review until a decision is recorded.', 'success')
    return redirect(url_for('main.assessment_review', item_id=item_id))


# Records an Approved or Rejected decision for the item's open review.
# The review id comes from the database, not the form, so it cannot be tampered with.
@bp.route('/item-assessment/<int:item_id>/decide/', methods=['POST'])
@login_required
@role_required(*DECISION_ROLES)
def decide(item_id):
    if get_item(item_id) is None:
        abort(404)
    assessment = get_open_assessment(item_id)
    if assessment is None:
        flash('This item has no open review, so no decision can be recorded.', 'warning')
        return redirect(url_for('main.assessment_review', item_id=item_id))

    form = DecisionForm()
    if not form.validate_on_submit():
        return render_review(item_id, form, 400)

    try:
        record_decision(item_id, assessment['assessmentId'], session['userId'],
                        form.decision.data, form.rationale.data,
                        form.conditions.data, form.valid_until.data)
    except ValueError as error:
        flash(str(error), 'danger')
        return redirect(url_for('main.assessment_review', item_id=item_id))

    if form.decision.data == 'Approved':
        flash('Decision recorded: Approved. The item is now Public and its waiting requests are approved.', 'success')
    else:
        flash('Decision recorded: Rejected. The item stays Restricted and its waiting requests are rejected.', 'success')
    return redirect(url_for('main.item_assessment'))

