# Purpose: Application initialisation and configuration
# Configures Flask, database connectivity, Blueprints and shared application functionality

from flask import Flask, render_template, session, request, abort
from flask_bootstrap import Bootstrap5
from flask_mysqldb import MySQL
from .forms import LogoutForm
from pathlib import Path

database = MySQL()

# Read local MySQL password from the .env file
def get_db_password():
    env_path = Path(__file__).resolve().parent.parent / '.env'

    for line in env_path.read_text(encoding="utf-8-sig").splitlines():
        key, separator, value = line.partition('=')
     
        if separator and key.strip() == 'DB_PASSWORD':
            return value.strip()
    return None        

# create a function that creates a web application
# a web server will run this web application
def create_app():
    app = Flask(__name__)
    app.debug = False
    app.secret_key = "SecretKey1234" # TBD need to confirm if session info is necessary

    bootstrap = Bootstrap5(app)

    # MySQL configurations
    app.config['MYSQL_USER'] = 'root'
    app.config['MYSQL_DB'] = 'ifq582_assignment2'
    app.config['MYSQL_PASSWORD'] = get_db_password()
    app.config['MYSQL_HOST'] = 'localhost'
    app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

    # initialise the database connection
    database.init_app(app)
   
    # importing modules here to avoid circular references, register blueprints of routes
    from . import views
    
    app.register_blueprint(views.bp)

    # Prevent direct access to collection images through the static route
    @app.before_request
    def protect_collection_images():
        if request.endpoint == 'static':
            filename = request.view_args.get('filename', '')
            static_directory = Path(app.static_folder).resolve()
            image_directory = (static_directory / 'img').resolve()
            requested_file = (static_directory / filename).resolve()

            if requested_file.is_relative_to(image_directory):
                abort(403)
    
    @app.errorhandler(404)
    # inbuilt error handler for 404 errors, returns a custom 404 page
    def not_found(e):
        return render_template("404.html"), 404

    @app.errorhandler(403)
    # signed-in users without the right role (role_required) get a custom 403 page
    def forbidden(e):
        return render_template("403.html"), 403
    
    @app.errorhandler(500)
    def internal_error(e):
        return render_template("500.html"), 500
     
    from . import session

    @app.context_processor
    def inject_logout_form():
        return dict(logout_form=LogoutForm())
    
    return app