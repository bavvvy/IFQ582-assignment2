from flask import Blueprint, render_template, request, session, abort
from .models import get_items, get_item, get_item_labels

bp = Blueprint('main', __name__)

@bp.route('/')
def home():
    items = get_items()
    public_items = [item for item in items if item['accessLevel'] == 'Public']
    return render_template('landingPage.html', items=public_items)


@bp.route('/item-details/<int:item_id>/')
def item_details(item_id):
    item = get_item(item_id)

    if item is None or item['accessLevel'] != 'Public':
        abort(404)

    labels = get_item_labels(item_id)
 
    return render_template('itemDetailsPage.html', item=item, labels=labels)


@bp.route('/item-assessment/')
def item_assessment():
    return render_template('itemAssessmentPage.html')