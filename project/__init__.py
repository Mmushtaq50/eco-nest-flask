# project/__init__.py
# Application factory for Eco-Nest.
#
# DATABASE CONFIGURATION
# ----------------------
# By default the app uses SQLite (file: instance/econest.db) so it works
# immediately with NO extra setup — just run `python run.py`.
#
# To switch to MySQL:
#   1. Create the database:   mysql -u root -p < project/database.sql
#   2. Set environment variables (or edit the URI directly below):
#         set MYSQL_USER=root
#         set MYSQL_PASSWORD=yourpassword
#         set MYSQL_HOST=localhost
#         set MYSQL_DB=econest_db
#   3. Re-run the app. SQLAlchemy will use MySQL automatically.
#
# The app does NOT auto-run database.sql on startup for MySQL — the marker
# should import it manually (see README.txt for exact instructions).

import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

# Initialise extensions globally so models/views can import them
db           = SQLAlchemy()
login_manager = LoginManager()
csrf          = CSRFProtect()


def _build_db_uri():
    """
    Build the SQLAlchemy database URI.
    Reads MySQL credentials from environment variables if present;
    falls back to SQLite for zero-config local development.
    """
    mysql_user = os.environ.get('MYSQL_USER')
    mysql_pw   = os.environ.get('MYSQL_PASSWORD', '')
    mysql_host = os.environ.get('MYSQL_HOST', 'localhost')
    mysql_db   = os.environ.get('MYSQL_DB', 'econest_db')

    if mysql_user:
        # MySQL via PyMySQL (pure-Python driver — no system libs needed)
        return (f'mysql+pymysql://{mysql_user}:{mysql_pw}'
                f'@{mysql_host}/{mysql_db}?charset=utf8mb4')

    # Default: SQLite (works out of the box on any machine)
    return 'sqlite:///econest.db'


def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------
    app.config['SECRET_KEY'] = os.environ.get(
        'SECRET_KEY', 'eco-nest-dev-secret-change-in-production')

    app.config['SQLALCHEMY_DATABASE_URI']  = _build_db_uri()
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Propagate exceptions in debug mode so tracebacks appear in the terminal
    app.config['PROPAGATE_EXCEPTIONS'] = app.debug

    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB upload cap

    # ------------------------------------------------------------------
    # Initialise extensions
    # ------------------------------------------------------------------
    db.init_app(app)
    csrf.init_app(app)

    login_manager.init_app(app)
    login_manager.login_view         = 'main.login'
    login_manager.login_message      = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'

    # ------------------------------------------------------------------
    # Register blueprint
    # ------------------------------------------------------------------
    from project.views import main as main_blueprint
    app.register_blueprint(main_blueprint)

    # ------------------------------------------------------------------
    # Create tables + seed (SQLite only — MySQL uses database.sql)
    # ------------------------------------------------------------------
    with app.app_context():
        db.create_all()
        _seed_database()

    return app


# ---------------------------------------------------------------------------
# SEED DATA  (runs once when the user table is empty)
# ---------------------------------------------------------------------------
def _seed_database():
    """Populate the DB with sample data on first run (SQLite dev mode only)."""
    from project.models import (User, Property, Feature, PropertyFeature,
                                Enquiry, Offer, InspectionRequest, Bookmark)
    from werkzeug.security import generate_password_hash
    from datetime import date

    if User.query.first():
        return   # Already seeded — skip

    pw = generate_password_hash('password123')

    # ---- Users ----
    admin1    = User(first_name='Alice',  last_name='Admin',    email='alice@econest.com',  password_hash=pw, phone='0400000001', address='1 Admin St, Sydney',     role='admin')
    admin2    = User(first_name='Bob',    last_name='Boss',     email='bob@econest.com',    password_hash=pw, phone='0400000002', address='2 Admin Ave, Melbourne', role='admin')
    landlord1 = User(first_name='Laura',  last_name='Landlord', email='laura@econest.com',  password_hash=pw, phone='0400000003', address='3 Landlord Ln, Brisbane',role='landlord')
    landlord2 = User(first_name='Leo',    last_name='Leaser',   email='leo@econest.com',    password_hash=pw, phone='0400000004', address='4 Lease Rd, Perth',      role='landlord')
    tenant1   = User(first_name='Tom',    last_name='Tenant',   email='tom@econest.com',    password_hash=pw, phone='0400000005', address='5 Tenant Tce, Adelaide', role='tenant')
    tenant2   = User(first_name='Tina',   last_name='Renter',   email='tina@econest.com',   password_hash=pw, phone='0400000006', address='6 Renter Rd, Hobart',   role='tenant')

    db.session.add_all([admin1, admin2, landlord1, landlord2, tenant1, tenant2])
    db.session.flush()

    # ---- Eco Features ----
    feat_names = ['Solar Panels','Rainwater Tank','Low-Energy Lighting',
                  'Passive Design','Water Efficient Fixtures','Composting System',
                  'Double Glazed Windows','EV Charging Point','Green Roof','Battery Storage']
    feats = {n: Feature(name=n) for n in feat_names}
    db.session.add_all(feats.values())
    db.session.flush()

    # ---- Properties (15) — each with a unique image ----
    props_data = [
        # idx 0  — house1
        dict(landlord_id=landlord1.id, title='Green Sanctuary',
             description='Beautifully designed sustainable home with solar power and rainwater collection.',
             address='12 Green Street', city='Sydney', state='NSW',
             price_per_week=750, bedrooms=3, bathrooms=2, car_spaces=1,
             property_type='House', lease_term='12 months', pets_allowed=True,
             energy_rating='A', eco_score=94, availability=date(2026,6,1),
             main_image_url='img/house1.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
        # idx 1  — house2
        dict(landlord_id=landlord1.id, title='Rainwater Retreat',
             description='Spacious family home with state-of-the-art rainwater harvesting.',
             address='88 River Lane', city='Brisbane', state='QLD',
             price_per_week=890, bedrooms=4, bathrooms=2, car_spaces=2,
             property_type='House', lease_term='12 months', pets_allowed=False,
             energy_rating='A', eco_score=91, availability=date(2026,6,15),
             main_image_url='img/house2.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
        # idx 2  — house3
        dict(landlord_id=landlord2.id, title='Solar Heights Villa',
             description='Modern villa with rooftop solar array and passive cooling design.',
             address='45 Eco Avenue', city='Melbourne', state='VIC',
             price_per_week=620, bedrooms=2, bathrooms=1, car_spaces=1,
             property_type='House', lease_term='6 months', pets_allowed=True,
             energy_rating='B', eco_score=88, availability=date(2026,7,1),
             main_image_url='img/house3.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
        # idx 3  — house4
        dict(landlord_id=landlord2.id, title='Sunlit Cottage',
             description='Cosy cottage with EV charging and double-glazed windows.',
             address='7 Sunny Drive', city='Gold Coast', state='QLD',
             price_per_week=580, bedrooms=2, bathrooms=1, car_spaces=1,
             property_type='House', lease_term='12 months', pets_allowed=True,
             energy_rating='B', eco_score=85, availability=date(2026,6,10),
             main_image_url='img/house4.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
        # idx 4  — house5
        dict(landlord_id=landlord1.id, title='Leafy Homestead',
             description='Quiet bushland home with composting system and green roof.',
             address='22 Forest Way', city='Canberra', state='ACT',
             price_per_week=700, bedrooms=3, bathrooms=2, car_spaces=2,
             property_type='House', lease_term='12 months', pets_allowed=False,
             energy_rating='A', eco_score=92, availability=date(2026,5,30),
             main_image_url='img/house5.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
        # idx 5  — house6
        dict(landlord_id=landlord2.id, title='Riverside Haven',
             description='Three-bedroom riverside property with battery storage.',
             address='3 Riverbank Rd', city='Perth', state='WA',
             price_per_week=810, bedrooms=3, bathrooms=2, car_spaces=2,
             property_type='House', lease_term='12 months', pets_allowed=True,
             energy_rating='A', eco_score=89, availability=date(2026,7,15),
             main_image_url='img/house6.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
        # idx 6  — apt1
        dict(landlord_id=landlord1.id, title='Eco Pod Apartment',
             description='Compact city apartment with water-efficient fixtures.',
             address='101 City Lane', city='Sydney', state='NSW',
             price_per_week=450, bedrooms=1, bathrooms=1, car_spaces=0,
             property_type='Apartment', lease_term='6 months', pets_allowed=False,
             energy_rating='B', eco_score=80, availability=date(2026,6,1),
             main_image_url='img/apt1.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
        # idx 7  — apt2
        dict(landlord_id=landlord2.id, title='Urban Green Flat',
             description='Modern 2-bedroom flat with shared rooftop solar.',
             address='55 High Street', city='Melbourne', state='VIC',
             price_per_week=530, bedrooms=2, bathrooms=1, car_spaces=1,
             property_type='Apartment', lease_term='12 months', pets_allowed=False,
             energy_rating='B', eco_score=82, availability=date(2026,6,20),
             main_image_url='img/apt2.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
        # idx 8  — apt3
        dict(landlord_id=landlord1.id, title='Skyline Eco Suite',
             description='Penthouse apartment with green roof terrace.',
             address='200 Tower Blvd', city='Brisbane', state='QLD',
             price_per_week=980, bedrooms=3, bathrooms=2, car_spaces=2,
             property_type='Apartment', lease_term='12 months', pets_allowed=True,
             energy_rating='A', eco_score=93, availability=date(2026,8,1),
             main_image_url='img/apt3.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
        # idx 9  — apt4
        dict(landlord_id=landlord2.id, title='Harbor View Apartment',
             description='Waterfront apartment with passive design and EV charging.',
             address='9 Harbor Walk', city='Sydney', state='NSW',
             price_per_week=870, bedrooms=2, bathrooms=2, car_spaces=1,
             property_type='Apartment', lease_term='12 months', pets_allowed=False,
             energy_rating='A', eco_score=87, availability=date(2026,7,1),
             main_image_url='img/apt4.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
        # idx 10 — townhouse1
        dict(landlord_id=landlord1.id, title='Twin Gable Townhouse',
             description='Stylish townhouse with solar panels and composting.',
             address='14 Gable Close', city='Adelaide', state='SA',
             price_per_week=660, bedrooms=3, bathrooms=2, car_spaces=1,
             property_type='Townhouse', lease_term='12 months', pets_allowed=True,
             energy_rating='B', eco_score=86, availability=date(2026,6,5),
             main_image_url='img/townhouse1.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
        # idx 11 — townhouse2
        dict(landlord_id=landlord2.id, title='Courtyard Green Terrace',
             description='Terraced townhouse with rainwater tank and courtyard.',
             address='32 Terrace Row', city='Hobart', state='TAS',
             price_per_week=590, bedrooms=2, bathrooms=1, car_spaces=1,
             property_type='Townhouse', lease_term='6 months', pets_allowed=False,
             energy_rating='B', eco_score=83, availability=date(2026,6,25),
             main_image_url='img/townhouse2.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
        # idx 12 — townhouse3
        dict(landlord_id=landlord1.id, title='Northgate Eco Townhouse',
             description='Three-storey townhouse with battery storage.',
             address='8 North Gate Lane', city='Darwin', state='NT',
             price_per_week=720, bedrooms=3, bathrooms=3, car_spaces=2,
             property_type='Townhouse', lease_term='12 months', pets_allowed=True,
             energy_rating='A', eco_score=90, availability=date(2026,7,10),
             main_image_url='img/townhouse3.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
        # idx 13 — studio1
        dict(landlord_id=landlord2.id, title='Minimalist Eco Studio',
             description='Thoughtfully designed studio with low-energy appliances.',
             address='6 Studio Lane', city='Melbourne', state='VIC',
             price_per_week=350, bedrooms=0, bathrooms=1, car_spaces=0,
             property_type='Studio', lease_term='3 months', pets_allowed=False,
             energy_rating='C', eco_score=75, availability=date(2026,5,28),
             main_image_url='img/studio1.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
        # idx 14 — studio2
        dict(landlord_id=landlord1.id, title='Garden Studio Retreat',
             description='Standalone studio in a sustainable garden setting.',
             address='18 Garden Path', city='Byron Bay', state='NSW',
             price_per_week=420, bedrooms=0, bathrooms=1, car_spaces=0,
             property_type='Studio', lease_term='6 months', pets_allowed=True,
             energy_rating='B', eco_score=78, availability=date(2026,6,8),
             main_image_url='img/studio2.jpg', agreement_doc='docs/rental_agreement.pdf', energy_cert_doc='docs/energy_cert.pdf'),
    ]

    props = []
    for d in props_data:
        p = Property(**d)
        db.session.add(p)
        props.append(p)
    db.session.flush()

    # ---- Property–Feature links ----
    links = [
        (0, ['Solar Panels','Rainwater Tank','Low-Energy Lighting','Water Efficient Fixtures']),
        (1, ['Rainwater Tank','Low-Energy Lighting','Composting System']),
        (2, ['Solar Panels','Passive Design','Battery Storage']),
        (3, ['Double Glazed Windows','EV Charging Point','Low-Energy Lighting']),
        (4, ['Composting System','Green Roof','Rainwater Tank']),
        (5, ['Solar Panels','Battery Storage','Water Efficient Fixtures']),
        (6, ['Water Efficient Fixtures','Low-Energy Lighting']),
        (7, ['Solar Panels','Low-Energy Lighting','Passive Design']),
        (8, ['Green Roof','Double Glazed Windows','Solar Panels']),
        (9, ['Passive Design','EV Charging Point','Water Efficient Fixtures']),
        (10,['Solar Panels','Composting System','Low-Energy Lighting']),
        (11,['Rainwater Tank','Low-Energy Lighting']),
        (12,['Battery Storage','Solar Panels','Low-Energy Lighting']),
        (13,['Low-Energy Lighting','Water Efficient Fixtures']),
        (14,['Rainwater Tank','Low-Energy Lighting']),
    ]
    for idx, feat_list in links:
        for fn in feat_list:
            db.session.add(PropertyFeature(property_id=props[idx].id,
                                           feature_id=feats[fn].id))

    # ---- Enquiries ----
    db.session.add_all([
        Enquiry(tenant_id=tenant1.id, property_id=props[0].id, message='Is the property still available?', status='new'),
        Enquiry(tenant_id=tenant2.id, property_id=props[0].id, message='Can you confirm the pet policy?', status='responded'),
        Enquiry(tenant_id=tenant1.id, property_id=props[2].id, message='What is the earliest move-in date?', status='new'),
        Enquiry(tenant_id=tenant2.id, property_id=props[6].id, message='Is parking available nearby?', status='closed'),
        Enquiry(tenant_id=tenant1.id, property_id=props[9].id, message='Does the EV charger support all car types?', status='new'),
    ])

    # ---- Offers ----
    db.session.add_all([
        Offer(tenant_id=tenant1.id, property_id=props[0].id, proposed_rent=730, move_in_date=date(2026,6,15), message='Can move in mid-June.', status='accepted'),
        Offer(tenant_id=tenant2.id, property_id=props[2].id, proposed_rent=590, move_in_date=date(2026,7,1),  message='Happy to sign 12-month lease.', status='rejected'),
        Offer(tenant_id=tenant1.id, property_id=props[6].id, proposed_rent=440, move_in_date=date(2026,6,5),  message='Offering slightly above asking.', status='pending'),
    ])

    # ---- Bookmarks ----
    db.session.add_all([
        Bookmark(tenant_id=tenant1.id, property_id=props[0].id,  personal_note='Love the eco features and location.'),
        Bookmark(tenant_id=tenant1.id, property_id=props[1].id,  personal_note='Slightly expensive but very sustainable.'),
        Bookmark(tenant_id=tenant2.id, property_id=props[2].id,  personal_note='Great solar setup.'),
        Bookmark(tenant_id=tenant2.id, property_id=props[6].id,  personal_note='Perfect for solo living.'),
        Bookmark(tenant_id=tenant1.id, property_id=props[9].id,  personal_note='Close to work and has EV charging.'),
    ])

    # ---- Inspection Requests ----
    db.session.add_all([
        InspectionRequest(tenant_id=tenant1.id, property_id=props[0].id, preferred_date=date(2026,6,5),  message='Saturday morning works.', status='confirmed'),
        InspectionRequest(tenant_id=tenant2.id, property_id=props[2].id, preferred_date=date(2026,7,3),  message='Any time after noon.', status='pending'),
        InspectionRequest(tenant_id=tenant1.id, property_id=props[6].id, preferred_date=date(2026,6,10), message='Weekday evenings preferred.', status='cancelled'),
    ])

    db.session.commit()
    print('✅ Eco-Nest sample data seeded successfully.')
