# Purpose: Reusable application access controls
# Provides decorators for checking user authentication before executing protected routes

from functools import wraps
from flask import session, redirect, url_for, abort
from .models import get_user_by_id

def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'userId' not in session:
            return redirect(url_for('main.login'))

        user = get_user_by_id(session.get('userId'))
        if user is None:
            session.clear()
            return redirect(url_for('main.login'))
        session['role'] = user['role']

        return func(*args, **kwargs)
    return wrapper

# Only lets users with one of the given roles open the page.
# Use it under @login_required, for example:
#     @bp.route('/admin/users/')
#     @login_required
#     @role_required('Admin')
# Signed-in users without the role get a 403 (Forbidden) error.
def role_required(*roles):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if 'userId' not in session:
                return redirect(url_for('main.login'))
            if session.get('role') not in roles:
                abort(403)
            return func(*args, **kwargs)
        return wrapper
    return decorator
