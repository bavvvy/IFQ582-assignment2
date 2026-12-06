from flask import Blueprint, render_template, request, session

bp = Blueprint('main', __name__)

@bp.route('/')
def home():
    return render_template('landingPage.html')

# Remove # once template is ready to be used
#@bp.route('/item-details/')
#def item_details():
#    return render_template('itemDetailsPage.html')

@bp.route('/item-assessment/')
def item_assessment():
    return render_template('itemAssessmentPage.html')