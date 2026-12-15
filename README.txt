INDIGENOUS COLLECTIONS PORTAL
IFQ582 Assignment 2

The Indigenous Collections Portal supports the preservation, discovery and respectful sharing of Indigenous cultural heritage. 
Visitors can browse and search a collection of historical photographs, archival documents, oral histories, cultural artefacts and language preservation materials.

While some materials are publicly available, others are subject to cultural access restrictions. 
Registered users can submit access requests for consideration by authorised community reviewers.

1. DEVELOPMENT ENVIRONMENT

The application was developed using Python, Flask, MySQL, HTML, CSS and Bootstrap. Python 3.12.10 has been used for local development.

Create and activate a local Python virtual environment and install the required dependencies:

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

2. DATABASE SETUP

Open MySQL Workbench, connect to your local MySQL server using the root account and execute the following SQL file:

    project/database.sql

This creates and populates the database:

    ifq582_assignment2

Please note that running this script again drops and recreates the database, including any changes made to existing records.

3. LOCAL CONFIGURATION

Copy the supplied .env.txt file to a new file named .env in the repository root alongside run.py.

Replace both placeholder values with your local configuration:

    DB_PASSWORD=your_mysql_password
    SECRET_KEY=your_flask_secret_key

Run the following command in the terminal to generate a secure Flask secret key:

    python -c "import secrets; print(secrets.token_hex(32))"

Copy the generated value into SECRET_KEY in the .env file.

The application reads this configuration using Python's standard library. No additional packages are required. Please note that the .env file is excluded from Git version control to protect local credentials.

4. RUNNING THE APPLICATION

From the repository root and with the virtual environment activated run:

    python run.py

Open the following address in your browser:

    http://127.0.0.1:5000

5. TEST USER ACCOUNTS

The database is pre-populated with example users representing each of the four roles.

    Admin:              g.holloway@meridian.example.edu.au
    Library Staff:      m.ellis@meridian.example.edu.au
    Community Reviewer: rose.marlow@example.org
    Public User:        priya.nair@example.com

Password for all test accounts: Portal2026!