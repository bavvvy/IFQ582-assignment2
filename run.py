# Purpose: Entry point for the Indigenous Collections Portal
# Creates and starts the Flask application for local use

from project import create_app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=False, port=5000)