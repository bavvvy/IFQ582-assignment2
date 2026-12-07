# Purpose: Reusable application access controls
# Provides decorators for checking user authentication before executing protected routes

from functools import wraps
from flask import session, redirect, url_for

def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'userId' not in session:
            return redirect(url_for('main.login'))
        return func(*args, **kwargs)
    return wrapper