# Purpose: Application initialisation and configuration.

# Sets up Flask, database connectivity, application routes and shared functionality.

from flask import Flask, render_template, request, abort
from flask_bootstrap import Bootstrap5
from flask_mysqldb import MySQL
from pathlib import Path
from .forms import LogoutForm

database = MySQL()

# Read a required configuration value from the local .env file
def get_config_value(config_key):
    env_path = Path(__file__).resolve().parent.parent / '.env'

    for line in env_path.read_text(encoding="utf-8-sig").splitlines():
        key, separator, value = line.partition('=')

        if separator and key.strip() == config_key and value.strip():
            return value.strip()

    raise ValueError(f"Missing configuration value: {config_key}")

# Create and configure the Flask application
def create_app():
    app = Flask(__name__)
    app.debug = False
    app.secret_key = get_config_value('SECRET_KEY')

    Bootstrap5(app)

    # Configure the connection to the local MySQL database
    app.config['MYSQL_USER'] = 'root'
    app.config['MYSQL_DB'] = 'ifq582_assignment2'
    app.config['MYSQL_PASSWORD'] = get_config_value("DB_PASSWORD")
    app.config['MYSQL_HOST'] = 'localhost'
    app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

    # Initialise the database connection
    database.init_app(app)

    # Register the application routes here to avoid circular imports
    from . import views

    app.register_blueprint(views.bp)

    # Collection images must be accessed through the protected image route
    # The placeholder is the only image that can be accessed directly
    @app.before_request
    def protect_collection_images():
        if request.endpoint == 'static':
            filename = request.view_args.get('filename', '')
            static_directory = Path(app.static_folder).resolve()
            image_directory = (static_directory / 'img').resolve()
            requested_file = (static_directory / filename).resolve()

            # Allow direct access to the placeholder image whilst protecting all collection images
            if requested_file.is_relative_to(image_directory) and filename != 'img/restricted-item.svg':
                abort(403)

    # Handle requests for pages or resources that do not exist
    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", heading="Page not found",
                               message="Sorry, but we cannot find the page you are looking for."), 404

    # Handle requests for pages or resources the user is not permitted to access
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("error.html", heading="Access denied",
                               message="Sorry, you do not have permission to access this page or resource."), 403

    # Handle internal server errors
    @app.errorhandler(500)
    def internal_error(e):
        return render_template("error.html", heading="Internal server error",
                               message="Sorry, but the server encountered an error. Please try again in a few minutes."), 500

    # Make the logout form available to the shared navigation template
    @app.context_processor
    def inject_logout_form():
        return dict(logout_form=LogoutForm())

    # Handle invalid requests or form submissions
    @app.errorhandler(400)
    def bad_request(e):
        return render_template("error.html", heading="Invalid request",
            message="The request could not be processed. Please return to the application and try again."), 400

    return app