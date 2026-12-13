INDIGENOUS COLLECTIONS PORTAL
IFQ582 – Assignment 2

1. DEVELOPMENT ENVIRONMENT

The application is developed using Python, Flask, MySQL, HTML, CSS and Bootstrap.

Python 3.12.10 has been used for local development.

Create and activate a local Python virtual environment and install the required dependencies:

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

2. DATABASE SETUP

Open MySQL Workbench and execute the following SQL file:

    project/database.sql

This creates and populates the database:

    ifq582_assignment2

Note: Running this script again drops and recreates the database, including any changes made to existing records.

3. LOCAL CONFIGURATION

Copy the supplied .env.txt file to a new file named .env in the repository root, alongside run.py.

Replace both placeholder values with your local configuration:

    DB_PASSWORD=your_mysql_password
    SECRET_KEY=your_flask_secret_key

To generate a secure Flask secret key, run the following command in the terminal:

python -c "import secrets; print(secrets.token_hex(32))"

Copy the generated value into SECRET_KEY in the .env file.

The application reads this configuration using Python's standard library. No additional packages are required.

The .env file is excluded from Git version control to prevent database passwords and secret keys from being shared.

4. RUNNING THE APPLICATION

From the repository root, with the virtual environment activated, run:

    python run.py

Open the following address in your browser:

    http://127.0.0.1:5000

5. TEST USER ACCOUNTS

The database is pre-populated with example users representing each of the four roles.

| Role | Email |
|---|---|
| Admin | g.holloway@meridian.example.edu.au |
| Library Staff | m.ellis@meridian.example.edu.au |
| Community Reviewer | rose.marlow@example.org |
| Public User | priya.nair@example.com |

All sample accounts currently use the following demonstration password:

    Portal2026!