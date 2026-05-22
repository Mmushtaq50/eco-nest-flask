# project/models.py
# SQLAlchemy ORM models for Eco-Nest.
#
# DATABASE CORRECTIONS FROM PROJECT 2
# =====================================
# 1. PROPERTY.features was a comma-separated string (1NF violation).
#    FIX: Extracted to FEATURE table + PROPERTY_FEATURE junction table.
#
# 2. LANDLORD and TENANT tables duplicated user attributes (2NF violation).
#    FIX: Single USER table with role discriminator (admin/landlord/tenant).
#
# 3. DOCUMENT table (Project 2) stored doc paths separately (unnecessary join).
#    FIX: agreement_doc and energy_cert_doc stored directly on PROPERTY
#    (1:1 relationship, stays in 3NF — both FDs on property.id).
#
# 4. datetime.utcnow deprecation (Python 3.12 warning).
#    FIX: Use sqlalchemy.func.now() for server-side defaults.

from sqlalchemy import func
from flask_login import UserMixin
from project import db, login_manager


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ---------------------------------------------------------------------------
# USER
# ---------------------------------------------------------------------------
class User(UserMixin, db.Model):
    __tablename__ = 'user'

    id            = db.Column(db.Integer, primary_key=True)
    first_name    = db.Column(db.String(50),  nullable=False)
    last_name     = db.Column(db.String(50),  nullable=False)
    email         = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    phone         = db.Column(db.String(20))
    address       = db.Column(db.String(255))
    role          = db.Column(db.String(20),  nullable=False, default='tenant')
    # FIX: use func.now() instead of deprecated datetime.utcnow
    created_at    = db.Column(db.DateTime, server_default=func.now())

    # Relationships
    properties      = db.relationship('Property',          back_populates='landlord',  lazy='dynamic', foreign_keys='Property.landlord_id')
    enquiries       = db.relationship('Enquiry',           back_populates='tenant',    lazy='dynamic', foreign_keys='Enquiry.tenant_id')
    offers          = db.relationship('Offer',             back_populates='tenant',    lazy='dynamic', foreign_keys='Offer.tenant_id')
    bookmarks       = db.relationship('Bookmark',          back_populates='tenant',    lazy='dynamic', foreign_keys='Bookmark.tenant_id')
    inspection_reqs = db.relationship('InspectionRequest', back_populates='tenant',    lazy='dynamic', foreign_keys='InspectionRequest.tenant_id')

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_landlord(self):
        return self.role == 'landlord'

    @property
    def is_tenant(self):
        return self.role == 'tenant'

    def __repr__(self):
        return f'<User {self.email} ({self.role})>'


# ---------------------------------------------------------------------------
# PROPERTY
# ---------------------------------------------------------------------------
class Property(db.Model):
    __tablename__ = 'property'

    id              = db.Column(db.Integer,     primary_key=True)
    landlord_id     = db.Column(db.Integer,     db.ForeignKey('user.id'), nullable=False)
    title           = db.Column(db.String(120), nullable=False)
    description     = db.Column(db.Text)
    address         = db.Column(db.String(200), nullable=False)
    city            = db.Column(db.String(80),  nullable=False)
    state           = db.Column(db.String(20),  nullable=False)
    price_per_week  = db.Column(db.Numeric(8,2),nullable=False)
    bedrooms        = db.Column(db.Integer,  default=0)
    bathrooms       = db.Column(db.Integer,  default=1)
    car_spaces      = db.Column(db.Integer,  default=0)
    property_type   = db.Column(db.String(30), nullable=False, default='House')
    lease_term      = db.Column(db.String(50))
    pets_allowed    = db.Column(db.Boolean, default=False)
    energy_rating   = db.Column(db.String(5))
    eco_score       = db.Column(db.Integer)
    availability    = db.Column(db.Date)
    main_image_url  = db.Column(db.String(255))
    agreement_doc   = db.Column(db.String(255))
    energy_cert_doc = db.Column(db.String(255))
    # FIX: func.now() replaces deprecated datetime.utcnow
    created_at      = db.Column(db.DateTime, server_default=func.now())
    updated_at      = db.Column(db.DateTime, server_default=func.now(), onupdate=func.now())

    landlord          = db.relationship('User',            back_populates='properties',   foreign_keys=[landlord_id])
    property_features = db.relationship('PropertyFeature', back_populates='property',     cascade='all, delete-orphan')
    enquiries         = db.relationship('Enquiry',         back_populates='property',     cascade='all, delete-orphan', lazy='dynamic')
    offers            = db.relationship('Offer',           back_populates='property',     cascade='all, delete-orphan', lazy='dynamic')
    bookmarks         = db.relationship('Bookmark',        back_populates='property',     cascade='all, delete-orphan', lazy='dynamic')
    inspection_reqs   = db.relationship('InspectionRequest', back_populates='property',  cascade='all, delete-orphan', lazy='dynamic')

    @property
    def feature_names(self):
        """Returns list of eco-feature name strings for this property."""
        return [pf.feature.name for pf in self.property_features]

    def __repr__(self):
        return f'<Property {self.id}: {self.title}>'


# ---------------------------------------------------------------------------
# FEATURE  (normalised eco-feature lookup — fixes Project 2 1NF violation)
# ---------------------------------------------------------------------------
class Feature(db.Model):
    __tablename__ = 'feature'

    id   = db.Column(db.Integer,    primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)

    property_features = db.relationship('PropertyFeature', back_populates='feature')

    def __repr__(self):
        return f'<Feature {self.name}>'


# ---------------------------------------------------------------------------
# PROPERTY_FEATURE  (many-to-many junction)
# ---------------------------------------------------------------------------
class PropertyFeature(db.Model):
    """
    Junction table.  Composite PK (property_id + feature_id) prevents
    duplicate associations and makes the relationship explicit.
    """
    __tablename__ = 'property_feature'

    property_id = db.Column(db.Integer, db.ForeignKey('property.id'), primary_key=True)
    feature_id  = db.Column(db.Integer, db.ForeignKey('feature.id'),  primary_key=True)

    property = db.relationship('Property', back_populates='property_features')
    feature  = db.relationship('Feature',  back_populates='property_features')


# ---------------------------------------------------------------------------
# ENQUIRY
# ---------------------------------------------------------------------------
class Enquiry(db.Model):
    __tablename__ = 'enquiry'

    id          = db.Column(db.Integer, primary_key=True)
    tenant_id   = db.Column(db.Integer, db.ForeignKey('user.id'),     nullable=False)
    property_id = db.Column(db.Integer, db.ForeignKey('property.id'), nullable=False)
    message     = db.Column(db.Text,    nullable=False)
    status      = db.Column(db.String(20), nullable=False, default='new')
    created_at  = db.Column(db.DateTime, server_default=func.now())
    updated_at  = db.Column(db.DateTime, server_default=func.now(), onupdate=func.now())

    tenant   = db.relationship('User',     back_populates='enquiries', foreign_keys=[tenant_id])
    property = db.relationship('Property', back_populates='enquiries', foreign_keys=[property_id])


# ---------------------------------------------------------------------------
# OFFER
# ---------------------------------------------------------------------------
class Offer(db.Model):
    __tablename__ = 'offer'

    id            = db.Column(db.Integer, primary_key=True)
    tenant_id     = db.Column(db.Integer, db.ForeignKey('user.id'),     nullable=False)
    property_id   = db.Column(db.Integer, db.ForeignKey('property.id'), nullable=False)
    proposed_rent = db.Column(db.Numeric(8,2))
    move_in_date  = db.Column(db.Date)
    message       = db.Column(db.Text)
    status        = db.Column(db.String(20), nullable=False, default='pending')
    created_at    = db.Column(db.DateTime, server_default=func.now())
    updated_at    = db.Column(db.DateTime, server_default=func.now(), onupdate=func.now())

    tenant   = db.relationship('User',     back_populates='offers',   foreign_keys=[tenant_id])
    property = db.relationship('Property', back_populates='offers',   foreign_keys=[property_id])


# ---------------------------------------------------------------------------
# INSPECTION REQUEST
# ---------------------------------------------------------------------------
class InspectionRequest(db.Model):
    __tablename__ = 'inspection_request'

    id             = db.Column(db.Integer, primary_key=True)
    tenant_id      = db.Column(db.Integer, db.ForeignKey('user.id'),     nullable=False)
    property_id    = db.Column(db.Integer, db.ForeignKey('property.id'), nullable=False)
    preferred_date = db.Column(db.Date)
    message        = db.Column(db.Text)
    status         = db.Column(db.String(20), nullable=False, default='pending')
    created_at     = db.Column(db.DateTime, server_default=func.now())

    tenant   = db.relationship('User',     back_populates='inspection_reqs', foreign_keys=[tenant_id])
    property = db.relationship('Property', back_populates='inspection_reqs', foreign_keys=[property_id])


# ---------------------------------------------------------------------------
# BOOKMARK
# ---------------------------------------------------------------------------
class Bookmark(db.Model):
    __tablename__ = 'bookmark'

    id            = db.Column(db.Integer, primary_key=True)
    tenant_id     = db.Column(db.Integer, db.ForeignKey('user.id'),     nullable=False)
    property_id   = db.Column(db.Integer, db.ForeignKey('property.id'), nullable=False)
    personal_note = db.Column(db.Text)
    created_at    = db.Column(db.DateTime, server_default=func.now())
    updated_at    = db.Column(db.DateTime, server_default=func.now(), onupdate=func.now())

    tenant   = db.relationship('User',     back_populates='bookmarks', foreign_keys=[tenant_id])
    property = db.relationship('Property', back_populates='bookmarks', foreign_keys=[property_id])
