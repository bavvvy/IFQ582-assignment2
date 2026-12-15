# Purpose: Application routing and request handling

# Connects user requests, database operations, forms and HTML templates

from pathlib import Path
from uuid import uuid4
from flask import Blueprint, render_template, request, session, abort, redirect, url_for, flash, send_from_directory, current_app
from werkzeug.security import check_password_hash, generate_password_hash
from .models import (get_items, get_item, get_item_labels, get_user_by_email, create_user, get_users,
                     get_open_assessments, get_open_assessment, open_assessment, record_decision,
                     get_all_requests, get_assessment_comments, add_assessment_comment,
                     get_decision_history, get_labels, update_cultural_metadata, update_user_role,
                     create_access_request, has_open_request, has_approved_request,
                     get_requests_by_user, get_access_request, update_user_status,
                     search_items, get_item_types, get_cultural_groups,
                     create_item, update_item, delete_item, get_item_delete_summary,
                     get_completed_assessments, get_completed_assessment)
from .forms import (LoginForm, LogoutForm, RegisterForm, UserAdministrationForm, DecisionForm,
                    StartReviewForm, CommentForm, MetadataForm, AccessRequestForm, SearchForm,
                    ItemForm, DeleteItemForm, UserStatusForm)
from .wrappers import login_required, role_required

# Register application routes through the main Blueprint
bp = Blueprint('main', __name__)

# Roles permitted to perform different actions within the portal
ASSESSMENT_ROLES = ('Admin', 'Community Reviewer', 'Library Staff')
DECISION_ROLES = ('Admin', 'Community Reviewer')
COMMENT_ROLES = ('Admin', 'Community Reviewer', 'Library Staff')
METADATA_ROLES = ('Admin', 'Community Reviewer')
ITEM_EDIT_ROLES = ('Admin', 'Library Staff')
ITEM_DELETE_ROLES = ('Admin',)
REQUEST_ROLES = ('Admin', 'Community Reviewer', 'Library Staff')

# Roles permitted to view restricted item details and collection images
# Public items can be viewed by all authenticated users
FULL_DETAIL_ROLES = ('Admin', 'Library Staff', 'Community Reviewer')
IMAGE_ROLES = ('Admin', 'Library Staff', 'Community Reviewer')


# ---------------------------------------------------------------------
# Shared helper functions
# ---------------------------------------------------------------------

# Check whether the user can view the full details of a collection item
def can_view_full_item(item):
    if item['accessLevel'] == 'Public' or session.get('role') in FULL_DETAIL_ROLES:
        return True

    return (item['accessLevel'] == 'Restricted'
            and session.get('role') == 'Public User'
            and has_approved_request(session['userId'], item['itemId']))

# Options for the Traditional Knowledge labels list
def label_choices():
    return [(label['labelId'], label['labelName']) for label in get_labels()]

# Check whether the user can view the original collection image
def can_view_item_image(item):
    return can_view_full_item(item)


# ---------------------------------------------------------------------
# User accounts and administration
# ---------------------------------------------------------------------

# Authenticate the user and establish their session
@bp.route('/login/', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    error = None

    if form.validate_on_submit():
        email = form.email.data
        password = form.password.data
        user = get_user_by_email(email)

        if (user is not None and user['isActive'] and check_password_hash(user['passwordHash'], password)):

            # Clear any existing session before storing the authenticated user's details
            session.clear()
            session['userId'] = user['userId']
            session['fullName'] = user['fullName']
            session['role'] = user['role']
            session['sessionVersion'] = user['sessionVersion']

            return redirect(url_for('main.home'))

        error = 'Invalid email or password. Please try again.'

    return render_template('login.html', form=form, error=error)

# Log the user out and clear their session
@bp.route('/logout/', methods=['POST'])
@login_required
def logout():
    form = LogoutForm()

    if form.validate_on_submit():
        session.clear()
        return redirect(url_for('main.login'))

    abort(400)

# Register a new user account after validating the submitted details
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
            error = 'This email is already registered.'
        else:
            # Hash the password before saving the new account to the database
            password_hash = generate_password_hash(password)

            create_user(full_name, email, password_hash)

            flash('Account created successfully. Please log in.', 'success')
            return redirect(url_for('main.login'))

    return render_template('register.html', form=form, error=error)

# Display registered users, their roles and account statuses
@bp.route('/admin/users/')
@login_required
@role_required('Admin')
def user_administration():
    users = get_users()

    forms = {}
    status_forms = {}

    # Create separate role and account status forms for each user
    for user in users:
        forms[user['userId']] = UserAdministrationForm(data={'role': user['role']})

        status_forms[user['userId']] = UserStatusForm(data={'is_active': '0' if user['isActive'] else '1'})

    return render_template('userAdministration.html', forms=forms, status_forms=status_forms, users=users)

# Process changes to user roles submitted by an administrator
@bp.route('/role/<int:user_id>/', methods=['POST'])
@login_required
@role_required('Admin')
def role(user_id):
    form = UserAdministrationForm()

    if form.validate_on_submit():
        new_role = form.role.data
        result = update_user_role(user_id, new_role, session['userId'])

        if result == 'forbidden':
            abort(403)

        if result == 'not_found':
            abort(404)

        if result == 'last_admin':
            flash('Cannot remove the last active administrator.', 'warning')
            return redirect(url_for('main.user_administration'))

        flash('Role updated successfully.', 'success')
        return redirect(url_for('main.user_administration'))

    abort(400)

# Allow administrators to deactivate or reactivate user accounts
@bp.route('/admin/users/<int:user_id>/status/', methods=['POST'])
@login_required
@role_required('Admin')
def user_status(user_id):
    form = UserStatusForm()

    if not form.validate_on_submit():
        abort(400)

    is_active = form.is_active.data == '1'

    result = update_user_status(user_id, is_active, session['userId'])

    if result == 'forbidden':
        abort(403)

    if result == 'not_found':
        abort(404)

    if result == 'self_deactivation':
        flash('You cannot deactivate your own account.', 'warning')

    elif result == 'last_admin':
        flash('Cannot deactivate the last active administrator.', 'warning')

    elif result == 'unchanged':
        flash('The account already has this status.', 'info')

    elif result == 'success':
        if is_active:
            flash('Account reactivated successfully.', 'success')
        else:
            flash('Account deactivated successfully.', 'success')

    return redirect(url_for('main.user_administration'))


# ---------------------------------------------------------------------
# Catalogue search and filtering
# ---------------------------------------------------------------------

# Display the collection catalogue with keyword search and filtering
# Limit the information and images displayed according to the user's permissions
@bp.route('/')
@login_required
def home():
    full_access = session.get('role') in FULL_DETAIL_ROLES
    form = SearchForm(request.args)
    # Populate the filter options using metadata the user is permitted to access
    form.item_type.choices = [('', 'All categories')] + [
        (value, value) for value in get_item_types(public_only=not full_access)]
    form.cultural_group.choices = [('', 'All cultural groups')] + [
        (value, value) for value in get_cultural_groups(public_only=not full_access)]

    if not form.validate():
        return render_template('home.html', form=form, items=[], searched=True), 400

    items = search_items(form.keyword.data, form.item_type.data, form.cultural_group.data,
                         form.access_level.data, full_access=full_access)
    
    # Only pass the information needed for the catalogue cards to the template
    cards = [{'itemId': item['itemId'], 'title': item['title'], 'description': item['description'],
          'accessLevel': item['accessLevel'],
          'show_image': can_view_item_image(item),
          'has_image': bool(item['imageFile']) if can_view_item_image(item) else False} for item in items]
    if session.get('role') == 'Public User':
        request_statuses = {}
        for r in get_requests_by_user(session['userId']):
            if r['itemId'] not in request_statuses:
                request_statuses[r['itemId']] = r['status']

        for card in cards:
            card['request_status'] = request_statuses.get(card['itemId'])

    searched = any(request.args.get(name) for name in ('keyword', 'item_type', 'cultural_group', 'access_level'))

    return render_template('home.html', form=form, items=cards, searched=searched, public_highlights=sorted(search_items(access_level='Public'),
                         key=lambda item: item['itemId'], reverse=True)[:5])


# ---------------------------------------------------------------------
# Collection items and cultural labels
# ---------------------------------------------------------------------

# Display collection item details according to the user's permissions
# Allow Public Users to submit access requests for non-Public items
@bp.route('/item-details/<int:item_id>/', methods=['GET', 'POST'])
@login_required
def item_details(item_id):
    item = get_item(item_id)

    if item is None:
        abort(404)

    can_view_full = can_view_full_item(item)

    if can_view_full:
        labels = get_item_labels(item_id)
    else:
        # Only pass non-sensitive information to the template for users without full access
        item = {'itemId': item['itemId'], 'title': item['title'], 'accessLevel': item['accessLevel'],
                'description': item['description'],}
        labels = []

    # Retrieve the user's most recent access request for this item
    latest_request = None
    pending_request = False

    if session.get('role') == 'Public User':
        user_requests = get_requests_by_user(session['userId'])

        item_requests = [
            access_request for access_request in user_requests
            if access_request['itemId'] == item_id
        ]

        if item_requests:
            latest_request = item_requests[0]

            pending_request = any(
                access_request['status'] == 'Submitted'
                for access_request in item_requests
            )

    # Public Users can request access to Restricted items they cannot already view
    can_request_access = (session.get('role') == 'Public User' and item['accessLevel'] == 'Restricted'
                          and not can_view_full)

    form = AccessRequestForm() if can_request_access else None

    # Validate and process access requests submitted by authorised users
    if request.method == 'POST':
        if not can_request_access:
            abort(403)

        if form.validate_on_submit():
            user_id = session['userId']

            if has_open_request(user_id, item_id):
                flash('You already have a pending request for this item.', 'warning')

            else:
                try:
                    create_access_request(item_id=item_id, user_id=user_id, purpose=form.purpose.data,
                        contact_phone=form.contact_phone.data, preferred_date=form.preferred_date.data)

                    flash('Your access request has been submitted successfully.', 'success')

                except ValueError as error:
                    flash(str(error), 'warning')

            return redirect(url_for('main.item_details', item_id=item_id))

    return render_template('itemDetails.html', item=item, labels=labels, can_view_full=can_view_full,
                           can_request_access=can_request_access, form=form, latest_request=latest_request,
                           pending_request=pending_request)

# Serve collection images after checking the user's access permissions
@bp.route('/item-image/<int:item_id>/')
@login_required
def item_image(item_id):
    item = get_item(item_id)
    if item is None:
        abort(404)

    if not can_view_item_image(item):
        abort(403)

    if not item['imageFile']:
        abort(404)

    image_directory = Path(current_app.static_folder) / 'img'

    response = send_from_directory(image_directory, item['imageFile'])

    # Prevent cached images from being reused after access permissions change
    response.headers['Cache-Control'] = 'private, no-store'

    return response


# ---------------------------------------------------------------------
# Collection item management
# ---------------------------------------------------------------------

# Return the directory used to store collection images
def image_folder():
    return Path(current_app.static_folder) / 'img'

# Save an uploaded image using a unique filename to avoid naming conflicts
def save_uploaded_image(file):
    extension = file.filename.rsplit('.', 1)[-1].lower()
    if extension == 'jpeg':
        extension = 'jpg'
    filename = 'item-%s.%s' % (uuid4().hex[:12], extension)
    file.save(image_folder() / filename)
    return filename

# Remove an uploaded image while preserving the original sample images
def remove_uploaded_image(filename):
    if filename and filename.startswith('item-'):
        (image_folder() / filename).unlink(missing_ok=True)

# Convert empty or whitespace-only values to None for database storage
def blank_to_none(value):
    value = (value or '').strip()
    return value or None

# Convert submitted form values into a dictionary for database operations
def item_from_form(form):
    return {'title': form.title.data.strip(), 'description': form.description.data.strip(), 'itemType': form.item_type.data,
            'creator': blank_to_none(form.creator.data), 'creationDate': blank_to_none(form.creation_date.data),
            'provenance': blank_to_none(form.provenance.data), 'culturalGroup': form.cultural_group.data.strip(),
            'culturalNotes': blank_to_none(form.cultural_notes.data), 'accessConditions': blank_to_none(form.access_conditions.data)}

# Allow Admin and Library Staff to add collection items
# New items enter review before they can be made Public
@bp.route('/items/new/', methods=['GET', 'POST'])
@login_required
@role_required(*ITEM_EDIT_ROLES)
def add_item():
    form = ItemForm()
    form.labels.choices = label_choices()
    if form.validate_on_submit():
        item = item_from_form(form)
        if form.image.data:
            item['imageFile'] = save_uploaded_image(form.image.data)
        try:
            item_id = create_item(item, form.labels.data)
        except Exception:
            # Remove the uploaded image if the database operation fails
            remove_uploaded_image(item.get('imageFile'))
            raise
        flash('Item added. It is Under Review until a decision is recorded on the Item Assessment page.',
              'success')
        return redirect(url_for('main.item_details', item_id=item_id))
    status = 400 if form.is_submitted() else 200
    return render_template('itemForm.html', form=form, item=None, heading='Add an item'), status

# Allow Admin and Library Staff to edit collection items
# Changes require reassessment before public release
@bp.route('/items/<int:item_id>/edit/', methods=['GET', 'POST'])
@login_required
@role_required(*ITEM_EDIT_ROLES)
def edit_item(item_id):
    item = get_item(item_id)
    if item is None:
        abort(404)
    if request.method == 'GET':
        form = ItemForm(data={
            'title': item['title'], 'description': item['description'], 'item_type': item['itemType'], 'creator': item['creator'],
            'creation_date': item['creationDate'], 'provenance': item['provenance'],
            'cultural_group': item['culturalGroup'], 'cultural_notes': item['culturalNotes'],
            'access_conditions': item['accessConditions'], 'labels': [label['labelId'] for label in get_item_labels(item_id)]})
    else:
        form = ItemForm()
    form.labels.choices = label_choices()
    if item['itemType'] not in [value for value, label in form.item_type.choices]:
        form.item_type.choices.append((item['itemType'], item['itemType']))

    if form.validate_on_submit():
        changes = item_from_form(form)
        old_image = None

        if form.image.data:
            changes['imageFile'] = save_uploaded_image(form.image.data)
            old_image = item['imageFile']

        try:
            assessment_id = update_item(item_id, changes, form.labels.data)
        except Exception:
            remove_uploaded_image(changes.get('imageFile'))
            raise

        remove_uploaded_image(old_image)

        if assessment_id is not None:
            add_assessment_comment(assessment_id, session['userId'], session.get('role'), 'Updated the item details.')
            flash('Item details saved. The item is Under Review until a decision is recorded.',
                  'success')
        
        else:
            flash('No changes were made to the item.', 'info')

        return redirect(url_for('main.item_details', item_id=item_id))

    status = 400 if form.is_submitted() else 200
    return render_template('itemForm.html', form=form, item=item, heading='Edit item'), status

# Allow Admin to delete collection items after confirmation
# Prevent deletion while access requests are awaiting a decision
@bp.route('/items/<int:item_id>/delete/', methods=['GET', 'POST'])
@login_required
@role_required(*ITEM_DELETE_ROLES)
def remove_item(item_id):
    item = get_item(item_id)
    if item is None:
        abort(404)
    form = DeleteItemForm()
    if form.validate_on_submit():
        try:
            deleted = delete_item(item_id)
        except ValueError as error:
            flash(str(error), 'warning')
            return redirect(url_for('main.remove_item', item_id=item_id))
        if not deleted:
            abort(404)
        remove_uploaded_image(item['imageFile'])
        flash('"%s" has been deleted.' % item['title'], 'success')
        return redirect(url_for('main.home'))
    status = 400 if form.is_submitted() else 200
    return render_template('itemDelete.html', item=item, form=form, summary=get_item_delete_summary(item_id)), status


# ---------------------------------------------------------------------
# Access requests
# ---------------------------------------------------------------------

# Display all access requests with optional status filtering
@bp.route('/requests/')
@login_required
@role_required(*REQUEST_ROLES)
def access_requests():
    status = request.args.get('status', 'All')
    statuses = ('All', 'Submitted', 'Approved', 'Rejected')

    if status not in statuses:
        status = 'All'

    requests = get_all_requests()

    if status != 'All':
        requests = [r for r in requests if r['status'] == status]

    outstanding_requests = [r for r in requests if r['status'] == 'Submitted']
    completed_requests = [r for r in requests if r['status'] in ('Approved', 'Rejected')]

    return render_template('accessRequests.html', outstanding_requests=outstanding_requests,
                           completed_requests=completed_requests, selected_status=status, statuses=statuses)

# Prepare an individual access assessment
def render_access_review(request_id, decision_form=None, comment_form=None, status=200):
    access_request = get_access_request(request_id)

    if access_request is None:
        abort(404)

    item_id = access_request['itemId']
    item = get_item(item_id)
    if item is None:
        abort(404)

    is_open = (access_request['status'] == 'Submitted' and access_request['assessmentStatus'] == 'In review')

    return render_template('assessmentReview.html', item=item, labels=get_item_labels(item_id), access_request=access_request,
        assessment=access_request, requests=[access_request], can_edit_metadata=False,
        comments=get_assessment_comments(access_request['assessmentId']),
        history=[access_request] if access_request['decisionType'] else [],
        decision_form=decision_form if decision_form is not None else DecisionForm(),
        comment_form=comment_form if comment_form is not None else CommentForm(),
        can_decide=is_open and item['accessLevel'] == 'Restricted' and session.get('role') in DECISION_ROLES,
        can_comment=is_open and session.get('role') in COMMENT_ROLES), status

# Display an individual access assessment
@bp.route('/requests/<int:request_id>/')
@login_required
@role_required(*REQUEST_ROLES)
def access_request_review(request_id):
    return render_access_review(request_id)

# Add a comment to an individual access assessment
@bp.route('/requests/<int:request_id>/comment/', methods=['POST'])
@login_required
@role_required(*COMMENT_ROLES)
def add_request_comment(request_id):
    access_request = get_access_request(request_id)

    if access_request is None:
        abort(404)

    if access_request['status'] != 'Submitted' or access_request['assessmentStatus'] != 'In review':
        flash('This access assessment is already closed.', 'warning')
        return redirect(url_for('main.access_request_review', request_id=request_id))

    form = CommentForm()

    if not form.validate_on_submit():
        return render_access_review(request_id, comment_form=form, status=400)

    add_assessment_comment(access_request['assessmentId'], session['userId'], session.get('role'),
                           form.comment_text.data, None, form.recommendation.data)

    flash('Comment added.', 'success')
    return redirect(url_for('main.access_request_review', request_id=request_id))

# Record a decision on an individual access request
@bp.route('/requests/<int:request_id>/decide/', methods=['POST'])
@login_required
@role_required(*DECISION_ROLES)
def decide_request(request_id):
    access_request = get_access_request(request_id)

    if access_request is None:
        abort(404)

    if access_request['status'] != 'Submitted' or access_request['assessmentStatus'] != 'In review':
        flash('This access assessment is already closed.', 'warning')
        return redirect(url_for('main.access_request_review', request_id=request_id))

    form = DecisionForm()

    if not form.validate_on_submit():
        return render_access_review(request_id, decision_form=form, status=400)

    try:
        record_decision(access_request['itemId'], access_request['assessmentId'], session['userId'],
                        form.decision.data, form.rationale.data, form.conditions.data, request_id=request_id)

    except ValueError as error:
        flash(str(error), 'danger')
        return redirect(url_for('main.access_request_review', request_id=request_id))

    flash('Access request decision recorded: %s.' % form.decision.data, 'success')
    return redirect(url_for('main.access_requests'))


# ---------------------------------------------------------------------
# Assessments and review decisions
# ---------------------------------------------------------------------

# Display the review queue, collection items available for assessment
# and completed assessment history
@bp.route('/item-assessment/')
@login_required
@role_required(*ASSESSMENT_ROLES)
def item_assessment():
    assessments = get_open_assessments()
    under_review = {a['itemId'] for a in assessments}
    other_items = [item for item in get_items() if item['itemId'] not in under_review]
    completed_assessments = get_completed_assessments()

    access_level = request.args.get('access_level', 'All')
    access_levels = ('All', 'Public', 'Restricted', 'Under Review')

    if access_level not in access_levels:
        access_level = 'All'

    if access_level != 'All':
        assessments = [a for a in assessments if a['accessLevel'] == access_level]
        other_items = [item for item in other_items if item['accessLevel'] == access_level]
        completed_assessments = [a for a in completed_assessments if a['accessLevel'] == access_level]

    return render_template('assessmentQueue.html', assessments=assessments, other_items=other_items,
                           completed_assessments=completed_assessments, start_form=StartReviewForm(),
                           selected_access_level=access_level, access_levels=access_levels)

# Display a completed assessment, including associated access requests,
# discussion comments and the final decision in a read-only interface
@bp.route('/item-assessment/history/<int:assessment_id>/')
@login_required
@role_required(*ASSESSMENT_ROLES)
def assessment_history(assessment_id):
    assessment = get_completed_assessment(assessment_id)

    if assessment is None:
        abort(404)

    return render_template('assessmentHistory.html', assessment=assessment, comments=get_assessment_comments(assessment_id))

# Prepare the assessment review page, including requests, comments and decision history
# Reuse submitted forms when validation errors need to be displayed
def render_review(item_id, decision_form, status=200, comment_form=None, metadata_form=None):
    item = get_item(item_id)
    if item is None:
        abort(404)
    labels = get_item_labels(item_id)
    assessment = get_open_assessment(item_id)
    comments = []
    # Retrieve discussion comments for the open assessment
    if assessment:
        comments = get_assessment_comments(assessment['assessmentId'])
    # Initialise forms that have not already been submitted
    if comment_form is None:
        comment_form = CommentForm()
    if metadata_form is None:
        metadata_form = MetadataForm(data={'cultural_group': item['culturalGroup'],
            'cultural_notes': item['culturalNotes'], 'access_conditions': item['accessConditions'],
            'labels': [label['labelId'] for label in labels],})
    metadata_form.labels.choices = label_choices()
    return render_template('assessmentReview.html', item=item, labels=labels,
                           assessment=assessment, decision_form=decision_form, start_form=StartReviewForm(),
                           can_decide=session.get('role') in DECISION_ROLES, comments=comments, comment_form=comment_form,
                           history=get_decision_history(item_id), metadata_form=metadata_form, can_comment=session.get('role') in COMMENT_ROLES,
                           can_edit_metadata=session.get('role') in METADATA_ROLES), status

# Allow authorised users to contribute to an open assessment discussion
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
                           form.comment_text.data, form.proposed_change.data, form.recommendation.data)
    flash('Comment added.', 'success')
    return redirect(url_for('main.assessment_review', item_id=item_id))

# Allow Admin and Community Reviewers to update cultural metadata and labels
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

    assessment_id = update_cultural_metadata(item_id, form.cultural_group.data, form.cultural_notes.data,
        form.access_conditions.data, form.labels.data, session['userId'])

    if assessment_id is not None:
        flash('Cultural metadata saved. The item is Under Review until a decision is recorded.', 'success')
    else:
        flash('No changes were made to the cultural metadata.', 'info')

    return redirect(url_for('main.assessment_review', item_id=item_id))

# Display the assessment review page for a specific collection item
@bp.route('/item-assessment/<int:item_id>/')
@login_required
@role_required(*ASSESSMENT_ROLES)
def assessment_review(item_id):
    return render_review(item_id, DecisionForm())

# Allow authorised users to initiate a review without an access request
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

# Allow Admin and Community Reviewers to record an assessment decision
@bp.route('/item-assessment/<int:item_id>/<int:assessment_id>/decide/', methods=['POST'])
@login_required
@role_required(*DECISION_ROLES)
def decide(item_id, assessment_id):
    if get_item(item_id) is None:
        abort(404)
    # Confirm that the submitted assessment is still the current open review
    assessment = get_open_assessment(item_id)
    if assessment is None or assessment['assessmentId'] != assessment_id:
        flash('This assessment is no longer current. Please review the latest assessment before submitting a decision.', 'warning')
        return redirect(url_for('main.assessment_review', item_id=item_id))

    form = DecisionForm()
    if not form.validate_on_submit():
        return render_review(item_id, form, 400)

    if form.decision.data == 'Approved' and not (form.conditions.data or '').strip():
        form.conditions.errors.append('Enter access conditions, or "No additional access conditions" if none apply.')
        return render_review(item_id, form, 400)

    try:
        record_decision(item_id, assessment_id, session['userId'],
                        form.decision.data, form.rationale.data, form.conditions.data, form.valid_until.data)
    except ValueError as error:
        flash(str(error), 'danger')
        return redirect(url_for('main.assessment_review', item_id=item_id))

    if form.decision.data == 'Approved':
        flash('Decision recorded: Approved. The item is now Public.', 'success')
    else:
        flash('Decision recorded: Rejected. The item is now Restricted.', 'success')
    return redirect(url_for('main.item_assessment'))

