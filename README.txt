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

DATABASE CONNECTION

Copy the supplied .env.txt file to a new file named .env in the repository root, alongside run.py.

Replace the placeholder value with your local MySQL password:

DB_PASSWORD=your_mysql_password

The application reads this configuration using Python's standard library. No additional packages are required.

The .env file is excluded from Git version control to prevent personal database passwords from being shared.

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

6. CURRENT DEVELOPMENT STATUS

As at 7 December 2026, the following foundational functionality is operational:

- Flask application initialisation and MySQL connectivity.
- Shared HTML templates, navigation and CSS.
- Dynamic retrieval and display of public collection items.
- Item details and associated cultural labels.
- User login, logout and session-based authentication.
- Redirects to the login page for unauthenticated users.
- Custom 404 and 500 error pages.

User registration, role-based authorisation, search and filtering, item management, access requests and assessment workflows remain under development.

The team planning and requirements documents are maintained separately in the shared Google Drive folder.

This README will be updated as development progresses.