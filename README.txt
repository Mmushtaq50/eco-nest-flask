============================================================
  Eco-Nest Sustainable Property Rental System
  Project 3 – Flask Web Application
============================================================

OVERVIEW
--------
Eco-Nest is a Flask web application for managing sustainable
property rentals. It supports three user roles (Admin, Landlord,
Tenant) and includes property listings, bookmarks, enquiries,
offers, and inspection requests.


TECH STACK
----------
- Python 3.10+
- Flask
- Flask-Login       (session management)
- Flask-SQLAlchemy  (ORM, SQLite by default)
- Flask-WTF         (CSRF-protected forms)
- Bootstrap 5.3     (CDN)
- SQLite (dev)  /  MySQL (production)


FOLDER STRUCTURE
----------------
eco_nest/
├── run.py
├── README.txt
└── project/
    ├── __init__.py          (app factory + seed data)
    ├── models.py            (SQLAlchemy models)
    ├── forms.py             (WTForms definitions)
    ├── views.py             (route handlers)
    ├── database.sql         (MySQL creation + seed script)
    ├── static/
    │   ├── css/styles.css   (Project 1 custom CSS)
    │   ├── img/             (house1.jpg, house2.jpg, house3.jpg)
    │   └── docs/            (rental_agreement.pdf, energy_cert.pdf)
    └── templates/
        ├── base.html
        ├── index.html
        ├── property_details.html
        ├── property_listings.html
        ├── bookmarks.html
        ├── login.html
        ├── register.html
        ├── add_edit_property.html
        ├── admin_users.html
        ├── admin_user_form.html
        ├── error.html
        └── includes/
            ├── _navbar.html
            └── _footer.html


SETUP INSTRUCTIONS (SQLite — Development)
------------------------------------------
1. Install Python 3.10 or later
   https://www.python.org/downloads/

2. Open a terminal and navigate to the project root:
   cd path/to/eco_nest

3. Create and activate a virtual environment:
   python -m venv venv

   Windows:   venv\Scripts\activate
   Mac/Linux: source venv/bin/activate

4. Install dependencies:
   pip install flask flask-login flask-sqlalchemy flask-wtf email-validator

5. Run the application:
   python run.py

6. Open your browser:
   http://127.0.0.1:5000

The database (econest.db) will be created automatically in
project/instance/ and seeded with sample data on first run.


SETUP INSTRUCTIONS (MySQL — Production)
-----------------------------------------
1. Create the MySQL database:
   mysql -u root -p < project/database.sql

   NOTE: The SQL file uses placeholder password hashes.
   For real hashed passwords, use the SQLite + seed approach
   above, then export data, OR generate hashes with Python:
       from werkzeug.security import generate_password_hash
       print(generate_password_hash('password123'))

2. Edit project/__init__.py and update the database URI:
   app.config['SQLALCHEMY_DATABASE_URI'] = \
       'mysql+pymysql://USERNAME:PASSWORD@localhost/econest_db'

3. Install PyMySQL:
   pip install pymysql

4. Run:
   python run.py


EXAMPLE LOGIN CREDENTIALS
--------------------------
All accounts use the password:  password123

Role      | Email                | Password
----------|----------------------|----------
Admin     | alice@econest.com    | password123
Admin     | bob@econest.com      | password123
Landlord  | laura@econest.com    | password123
Landlord  | leo@econest.com      | password123
Tenant    | tom@econest.com      | password123
Tenant    | tina@econest.com     | password123


KEY PAGES
----------
/                       Home (browse + filter properties)
/login                  Log in
/register               Register (tenant only)
/logout                 Log out
/property/<id>          Property detail + tenant forms
/listings               Landlord/Admin dashboard
/listings/add           Add new property
/listings/<id>/edit     Edit property
/bookmarks              Tenant saved homes
/admin/users            Admin user management
/admin/users/add        Add user (admin only)
/admin/users/<id>/edit  Edit user (admin only)


DATABASE DESIGN (3NF CORRECTIONS FROM PROJECT 2)
-------------------------------------------------
1. Feature normalisation (1NF fix):
   - OLD: PROPERTY stored features as a comma-separated string.
   - NEW: FEATURE table (id, name) + PROPERTY_FEATURE junction.

2. Single USER table (2NF fix):
   - OLD: Separate LANDLORD and TENANT tables duplicated attributes.
   - NEW: Single USER table with a role column ('admin','landlord','tenant').
     All user attributes are fully determined by the primary key (user.id).

3. Document columns on PROPERTY (3NF fix):
   - OLD: Separate DOCUMENT table with a category column.
   - NEW: agreement_doc and energy_cert_doc paths stored directly on
     PROPERTY. Each property has exactly one of each (1:1), so this
     is in 3NF and simpler to query.

4. Relationship labels:
   - All foreign keys and back-references are explicitly named.
   - Junction table uses a composite PK (property_id + feature_id).


NOTES
-----
- app.debug is set to False as required.
- CSRF protection is enabled on all forms (Flask-WTF).
- Passwords are hashed with werkzeug.security (pbkdf2:sha256).
- Flask-Admin is NOT used; all access control is manual via decorators.
- Custom error pages for 404, 403, and 500 are implemented.

============================================================
