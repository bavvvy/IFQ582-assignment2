# Purpose: Application routing and request handling
# Connects user requests, database operations, forms and HTML templates

from flask import Blueprint, render_template, request, session, abort, redirect, url_for
from werkzeug.security import check_password_hash
from .models import get_items, get_item, get_item_labels, get_user_by_email
from .forms import LoginForm, LogoutForm
from .wrappers import login_required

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


@bp.route('/item-assessment/')
@login_required
def item_assessment():
    return render_template('itemAssessmentPage.html')

