# import flask - from package import class
from flask import Flask, render_template, session
from flask_bootstrap import Bootstrap5
from flask_mysqldb import MySQL

database = MySQL()

# create a function that creates a web application
# a web server will run this web application
def create_app():
    app = Flask(__name__)
    app.debug = False
    app.secret_key = "SecretKey1234"
    # MySQL configurations
    app.config['MYSQL_USER'] = 'root'
    app.config['MYSQL_PASSWORD'] = '.!User1234'
    app.config['MYSQL_DB'] = 'ifq582_assignment2'
    app.config['MYSQL_HOST'] = 'localhost'
    app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

    # initialise the database connection
    database.init_app(app)

    bootstrap = Bootstrap5(app)
    
    # importing modules here to avoid circular references, register blueprints of routes
    from . import views
    app.register_blueprint(views.bp)
    @app.errorhandler(404)
    # inbuilt error handler for 404 errors, returns a custom 404 page
    def not_found(e):
        return render_template("404.html")
    
    @app.errorhandler(500)
    def not_found(e):
        return render_template("500.html")
     
    from . import session
    
    return app