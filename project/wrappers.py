# Purpose: Reusable application access controls.

# Provides decorators to check whether users are logged in and have
# the required permissions to access specific routes.

from functools import wraps
from flask import session, redirect, url_for, abort
from .models import get_user_by_id


#Check that the user is logged in before allowing access to the route
def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'userId' not in session:
            return redirect(url_for('main.login'))

        # Check that the user still exists in the database and refresh their role
        user = get_user_by_id(session.get('userId'))
        if user is None:
            session.clear()
            return redirect(url_for('main.login'))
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
