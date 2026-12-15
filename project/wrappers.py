# Purpose: Reusable application access controls.

# Provides decorators to check whether users are logged in and have
# the required permissions to access specific routes.

from functools import wraps
from flask import session, redirect, url_for, abort
from .models import get_user_by_id


# Check that the user is logged in and their account and session remain valid
def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'userId' not in session:
            return redirect(url_for('main.login'))

        # Retrieve the current account details
        user = get_user_by_id(session.get('userId'))

        # Reject missing or inactive accounts and invalidated sessions
        if (user is None or not user['isActive'] or session.get('sessionVersion') != user['sessionVersion']):
            session.clear()
            return redirect(url_for('main.login'))

        # Refresh the user's role to enforce current permissions
        session['role'] = user['role']

        return func(*args, **kwargs)

    return wrapper


# Restrict access to users with one of the specified roles
# Use below @login_required so that the user's current role is checked first
def role_required(*roles):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if 'userId' not in session:
                return redirect(url_for('main.login'))
            # Return an access denied error if the user does not have the required role
            if session.get('role') not in roles:
                abort(403)
            return func(*args, **kwargs)
        return wrapper
    return decorator
