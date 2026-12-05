# Note this is placeholder needed to get the app to run

from flask import Blueprint

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
    return '<h1 style="color:red;">Hello World!</h1>'  # This is the main page of the web application