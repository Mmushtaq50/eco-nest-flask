# project/views.py
# All route handlers (views) for Eco-Nest.
#
# Access control is implemented via three custom decorators:
#   @login_required      – user must be logged in
#   @landlord_required   – user must have role 'landlord' or 'admin'
#   @admin_required      – user must have role 'admin'
#
# Flask-Admin is NOT used.  All checks are manual.

from functools import wraps
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, abort)
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from project import db
from project.models import (User, Property, Feature, PropertyFeature,
                             Enquiry, Offer, InspectionRequest, Bookmark)
from project.forms import (RegistrationForm, LoginForm, PropertyForm,
                           EnquiryForm, OfferForm, InspectionForm,
                           BookmarkNoteForm, AdminUserForm,
                           EnquiryStatusForm, OfferStatusForm)

main = Blueprint('main', __name__)


# ===========================================================================
# CUSTOM ACCESS-CONTROL DECORATORS
# ===========================================================================

def landlord_required(f):
    """
    Decorator: restrict a route to landlords and admins.
    Redirects to login if not authenticated; returns 403 if wrong role.
    """
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.role not in ('landlord', 'admin'):
            flash('You need a landlord or admin account to access that page.', 'danger')
            return abort(403)
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """
    Decorator: restrict a route to admins only.
    Returns 403 for authenticated non-admins.
    """
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            flash('Administrator access required.', 'danger')
            return abort(403)
        return f(*args, **kwargs)
    return decorated_function


# ===========================================================================
# ERROR HANDLERS
# ===========================================================================

@main.app_errorhandler(404)
def not_found(e):
    """Custom 404 page."""
    return render_template('error.html', code=404,
                           message='Page not found.'), 404


@main.app_errorhandler(403)
def forbidden(e):
    """Custom 403 page."""
    return render_template('error.html', code=403,
                           message='You are not allowed to access this page.'), 403


@main.app_errorhandler(500)
def server_error(e):
    """Custom 500 page."""
    return render_template('error.html', code=500,
                           message='Something went wrong on our end. Please try again.'), 500


# ===========================================================================
# AUTHENTICATION ROUTES
# ===========================================================================

@main.route('/register', methods=['GET', 'POST'])
def register():
    """
    Public registration page.
    Normal registration ALWAYS creates a tenant account.
    Role selection is reserved for admin user-management pages.
    """
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    form = RegistrationForm()
    if form.validate_on_submit():
        hashed_pw = generate_password_hash(form.password.data)
        user = User(
            first_name    = form.first_name.data.strip(),
            last_name     = form.last_name.data.strip(),
            email         = form.email.data.strip().lower(),
            password_hash = hashed_pw,
            phone         = form.phone.data.strip() if form.phone.data else None,
            address       = form.address.data.strip() if form.address.data else None,
            role          = 'tenant'   # Always tenant for public registration
        )
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('main.login'))

    return render_template('register.html', form=form)


@main.route('/login', methods=['GET', 'POST'])
def login():
    """Login page with email and password."""
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            flash(f'Welcome back, {user.first_name}!', 'success')
            # Redirect to the page the user was trying to reach, or home
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.index'))
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('login.html', form=form)


@main.route('/logout')
@login_required
def logout():
    """Log the current user out and redirect to home."""
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))


# ===========================================================================
# HOME PAGE  (index)
# ===========================================================================

@main.route('/')
def index():
    """
    Home page: displays all available properties with search and filter.
    Available to all visitors (no login required).
    """
    # Collect filter parameters from the query string
    keyword      = request.args.get('keyword', '').strip()
    min_price    = request.args.get('min_price', type=int)
    max_price    = request.args.get('max_price', type=int)
    prop_type    = request.args.get('property_type', '').strip()
    feature_ids  = request.args.getlist('features', type=int)  # multi-select

    # Base query – only available properties (availability is set)
    query = Property.query

    # Keyword search across title, address, city, description
    if keyword:
        like = f'%{keyword}%'
        query = query.filter(
            db.or_(
                Property.title.ilike(like),
                Property.address.ilike(like),
                Property.city.ilike(like),
                Property.description.ilike(like)
            )
        )

    # Price range filter
    if min_price is not None:
        query = query.filter(Property.price_per_week >= min_price)
    if max_price is not None:
        query = query.filter(Property.price_per_week <= max_price)

    # Property type filter
    if prop_type:
        query = query.filter(Property.property_type == prop_type)

    # Feature filter: property must have ALL selected features
    for fid in feature_ids:
        # Use a subquery alias so multiple joins don't clash
        query = query.filter(
            Property.id.in_(
                db.session.query(PropertyFeature.property_id)
                  .filter(PropertyFeature.feature_id == fid)
            )
        )

    # Pagination: 6 properties per page
    PER_PAGE = 6
    page        = request.args.get('page', 1, type=int)
    pagination  = query.order_by(Property.created_at.desc()).paginate(
                      page=page, per_page=PER_PAGE, error_out=False)
    properties  = pagination.items

    all_features   = Feature.query.order_by(Feature.name).all()
    property_types = ['House', 'Apartment', 'Townhouse', 'Studio', 'Other']

    return render_template('index.html',
                           properties=properties,
                           pagination=pagination,
                           all_features=all_features,
                           property_types=property_types,
                           keyword=keyword,
                           min_price=min_price,
                           max_price=max_price,
                           selected_type=prop_type,
                           selected_features=feature_ids)


# ===========================================================================
# PROPERTY DETAILS
# ===========================================================================

@main.route('/property/<int:property_id>')
def property_details(property_id):
    """
    Property detail page.
    All visitors can view details.
    Logged-in tenants see forms: enquiry, offer, inspection, bookmark.
    """
    prop = Property.query.get_or_404(property_id)

    # Pre-populate tenant forms
    enquiry_form    = EnquiryForm()
    offer_form      = OfferForm()
    inspection_form = InspectionForm()
    bookmark_form   = BookmarkNoteForm()

    # Check if current tenant has already bookmarked this property
    existing_bookmark = None
    if current_user.is_authenticated and current_user.is_tenant:
        existing_bookmark = Bookmark.query.filter_by(
            tenant_id=current_user.id,
            property_id=property_id
        ).first()
        if existing_bookmark:
            bookmark_form.personal_note.data = existing_bookmark.personal_note

    return render_template('property_details.html',
                           prop=prop,
                           enquiry_form=enquiry_form,
                           offer_form=offer_form,
                           inspection_form=inspection_form,
                           bookmark_form=bookmark_form,
                           existing_bookmark=existing_bookmark)


@main.route('/property/<int:property_id>/enquiry', methods=['POST'])
@login_required
def submit_enquiry(property_id):
    """Handle tenant enquiry form submission."""
    if not current_user.is_tenant:
        flash('Only tenants can submit enquiries.', 'danger')
        return redirect(url_for('main.property_details', property_id=property_id))

    form = EnquiryForm()
    if form.validate_on_submit():
        enquiry = Enquiry(
            tenant_id   = current_user.id,
            property_id = property_id,
            message     = form.message.data.strip(),
            status      = 'new'
        )
        db.session.add(enquiry)
        db.session.commit()
        flash('Your enquiry has been sent!', 'success')
    else:
        flash('Please enter a message of at least 10 characters.', 'danger')

    return redirect(url_for('main.property_details', property_id=property_id))


@main.route('/property/<int:property_id>/offer', methods=['POST'])
@login_required
def submit_offer(property_id):
    """Handle tenant offer/application form submission."""
    if not current_user.is_tenant:
        flash('Only tenants can submit offers.', 'danger')
        return redirect(url_for('main.property_details', property_id=property_id))

    form = OfferForm()
    if form.validate_on_submit():
        offer = Offer(
            tenant_id     = current_user.id,
            property_id   = property_id,
            proposed_rent = form.proposed_rent.data,
            move_in_date  = form.move_in_date.data,
            message       = form.message.data.strip() if form.message.data else None,
            status        = 'pending'
        )
        db.session.add(offer)
        db.session.commit()
        flash('Your offer has been submitted!', 'success')
    else:
        flash('Please check your offer details and try again.', 'danger')

    return redirect(url_for('main.property_details', property_id=property_id))


@main.route('/property/<int:property_id>/inspection', methods=['POST'])
@login_required
def submit_inspection(property_id):
    """Handle tenant inspection request form submission."""
    if not current_user.is_tenant:
        flash('Only tenants can request inspections.', 'danger')
        return redirect(url_for('main.property_details', property_id=property_id))

    form = InspectionForm()
    if form.validate_on_submit():
        insp = InspectionRequest(
            tenant_id      = current_user.id,
            property_id    = property_id,
            preferred_date = form.preferred_date.data,
            message        = form.message.data.strip() if form.message.data else None,
            status         = 'pending'
        )
        db.session.add(insp)
        db.session.commit()
        flash('Inspection request sent!', 'success')
    else:
        flash('Please provide a preferred date.', 'danger')

    return redirect(url_for('main.property_details', property_id=property_id))


@main.route('/property/<int:property_id>/bookmark', methods=['POST'])
@login_required
def toggle_bookmark(property_id):
    """
    Add or update a bookmark for the current tenant.
    If the property is already bookmarked, update the note.
    """
    if not current_user.is_tenant:
        flash('Only tenants can bookmark properties.', 'danger')
        return redirect(url_for('main.property_details', property_id=property_id))

    form = BookmarkNoteForm()
    if form.validate_on_submit():
        existing = Bookmark.query.filter_by(
            tenant_id=current_user.id, property_id=property_id
        ).first()
        if existing:
            existing.personal_note = form.personal_note.data.strip()
            flash('Bookmark note updated.', 'success')
        else:
            bm = Bookmark(
                tenant_id     = current_user.id,
                property_id   = property_id,
                personal_note = form.personal_note.data.strip()
            )
            db.session.add(bm)
            flash('Property bookmarked!', 'success')
        db.session.commit()

    return redirect(url_for('main.property_details', property_id=property_id))


# ===========================================================================
# PROPERTY LISTINGS MANAGEMENT  (Landlord / Admin)
# ===========================================================================

@main.route('/listings')
@landlord_required
def property_listings():
    """
    Property management dashboard.
    Landlords see only their own properties.
    Admins see all properties.
    """
    if current_user.is_admin:
        properties = Property.query.order_by(Property.created_at.desc()).all()
    else:
        properties = Property.query.filter_by(
            landlord_id=current_user.id
        ).order_by(Property.created_at.desc()).all()

    return render_template('property_listings.html', properties=properties)


@main.route('/listings/add', methods=['GET', 'POST'])
@landlord_required
def add_property():
    """Create a new property listing."""
    form = PropertyForm()
    # Populate the multi-checkbox with available features
    form.features.choices = [(f.id, f.name) for f in Feature.query.order_by(Feature.name).all()]

    if form.validate_on_submit():
        prop = Property(
            landlord_id     = current_user.id,
            title           = form.title.data.strip(),
            description     = form.description.data.strip() if form.description.data else '',
            address         = form.address.data.strip(),
            city            = form.city.data.strip(),
            state           = form.state.data.strip(),
            price_per_week  = form.price_per_week.data,
            bedrooms        = form.bedrooms.data or 0,
            bathrooms       = form.bathrooms.data or 1,
            car_spaces      = form.car_spaces.data or 0,
            property_type   = form.property_type.data,
            lease_term      = form.lease_term.data.strip() if form.lease_term.data else '',
            pets_allowed    = form.pets_allowed.data,
            energy_rating   = form.energy_rating.data,
            eco_score       = form.eco_score.data or 0,
            availability    = form.availability.data,
            main_image_url  = form.main_image_url.data.strip() if form.main_image_url.data else 'img/house1.jpg',
            agreement_doc   = form.agreement_doc.data.strip() if form.agreement_doc.data else '',
            energy_cert_doc = form.energy_cert_doc.data.strip() if form.energy_cert_doc.data else '',
        )
        db.session.add(prop)
        db.session.flush()  # Get prop.id before adding features

        # Add selected features via the junction table
        for fid in form.features.data:
            pf = PropertyFeature(property_id=prop.id, feature_id=fid)
            db.session.add(pf)

        db.session.commit()
        flash('Property added successfully!', 'success')
        return redirect(url_for('main.property_listings'))

    return render_template('add_edit_property.html', form=form,
                           title='Add New Property', action='add')


@main.route('/listings/<int:property_id>/edit', methods=['GET', 'POST'])
@landlord_required
def edit_property(property_id):
    """
    Edit an existing property listing.
    Landlords can only edit their own properties; admins can edit any.
    """
    prop = Property.query.get_or_404(property_id)

    # Ownership check for landlords
    if not current_user.is_admin and prop.landlord_id != current_user.id:
        flash('You do not have permission to edit this property.', 'danger')
        return abort(403)

    form = PropertyForm(obj=prop)
    form.features.choices = [(f.id, f.name) for f in Feature.query.order_by(Feature.name).all()]

    if request.method == 'GET':
        # Pre-select current features in the checkbox list
        form.features.data = [pf.feature_id for pf in prop.property_features]

    if form.validate_on_submit():
        prop.title           = form.title.data.strip()
        prop.description     = form.description.data.strip() if form.description.data else ''
        prop.address         = form.address.data.strip()
        prop.city            = form.city.data.strip()
        prop.state           = form.state.data.strip()
        prop.price_per_week  = form.price_per_week.data
        prop.bedrooms        = form.bedrooms.data or 0
        prop.bathrooms       = form.bathrooms.data or 1
        prop.car_spaces      = form.car_spaces.data or 0
        prop.property_type   = form.property_type.data
        prop.lease_term      = form.lease_term.data.strip() if form.lease_term.data else ''
        prop.pets_allowed    = form.pets_allowed.data
        prop.energy_rating   = form.energy_rating.data
        prop.eco_score       = form.eco_score.data or 0
        prop.availability    = form.availability.data
        prop.main_image_url  = form.main_image_url.data.strip() if form.main_image_url.data else prop.main_image_url
        prop.agreement_doc   = form.agreement_doc.data.strip() if form.agreement_doc.data else ''
        prop.energy_cert_doc = form.energy_cert_doc.data.strip() if form.energy_cert_doc.data else ''

        # Replace feature associations: delete existing, re-add selected
        PropertyFeature.query.filter_by(property_id=prop.id).delete()
        for fid in form.features.data:
            db.session.add(PropertyFeature(property_id=prop.id, feature_id=fid))

        db.session.commit()
        flash('Property updated successfully!', 'success')
        return redirect(url_for('main.property_listings'))

    return render_template('add_edit_property.html', form=form,
                           title='Edit Property', action='edit', prop=prop)


@main.route('/listings/<int:property_id>/delete', methods=['POST'])
@landlord_required
def delete_property(property_id):
    """
    Delete a property listing.
    Landlords can delete only their own; admins can delete any.
    """
    prop = Property.query.get_or_404(property_id)

    if not current_user.is_admin and prop.landlord_id != current_user.id:
        flash('You do not have permission to delete this property.', 'danger')
        return abort(403)

    db.session.delete(prop)
    db.session.commit()
    flash(f'Property "{prop.title}" has been deleted.', 'success')
    return redirect(url_for('main.property_listings'))


# ---------------------------------------------------------------------------
# Enquiry status update (landlord dashboard)
# ---------------------------------------------------------------------------

@main.route('/enquiry/<int:enquiry_id>/status', methods=['POST'])
@landlord_required
def update_enquiry_status(enquiry_id):
    """
    Landlord updates the status of an enquiry on their property.
    Validates ownership before committing the change.
    """
    enquiry = Enquiry.query.get_or_404(enquiry_id)

    # Permission check
    if not current_user.is_admin and enquiry.property.landlord_id != current_user.id:
        abort(403)

    form = EnquiryStatusForm()
    if form.validate_on_submit():
        enquiry.status = form.status.data
        db.session.commit()
        flash('Enquiry status updated.', 'success')

    return redirect(url_for('main.property_listings'))


# ---------------------------------------------------------------------------
# Offer status update (landlord dashboard)
# ---------------------------------------------------------------------------

@main.route('/offer/<int:offer_id>/status', methods=['POST'])
@landlord_required
def update_offer_status(offer_id):
    """
    Landlord accepts or rejects an offer on their property.
    Validates ownership before committing the change.
    """
    offer = Offer.query.get_or_404(offer_id)

    if not current_user.is_admin and offer.property.landlord_id != current_user.id:
        abort(403)

    form = OfferStatusForm()
    if form.validate_on_submit():
        offer.status = form.status.data
        db.session.commit()
        flash('Offer status updated.', 'success')

    return redirect(url_for('main.property_listings'))


# ===========================================================================
# BOOKMARKS  (Tenant only)
# ===========================================================================

@main.route('/bookmarks')
@login_required
def bookmarks():
    """
    Saved / bookmarked properties page.
    Accessible only to tenants (admins and landlords are redirected).
    Includes a summary of the tenant's last 5 enquiries.
    """
    if not current_user.is_tenant:
        flash('Saved Homes is only available to tenants.', 'warning')
        return redirect(url_for('main.index'))

    saved = (Bookmark.query
             .filter_by(tenant_id=current_user.id)
             .order_by(Bookmark.created_at.desc())
             .all())

    # Last 5 enquiries submitted by this tenant for the activity summary
    recent_enquiries = (Enquiry.query
                        .filter_by(tenant_id=current_user.id)
                        .order_by(Enquiry.created_at.desc())
                        .limit(5)
                        .all())

    # Build per-bookmark note-edit forms (keyed by bookmark id)
    note_forms = {bm.id: BookmarkNoteForm(prefix=str(bm.id)) for bm in saved}

    return render_template('bookmarks.html',
                           saved=saved,
                           recent_enquiries=recent_enquiries,
                           note_forms=note_forms)


@main.route('/bookmarks/<int:bookmark_id>/remove', methods=['POST'])
@login_required
def remove_bookmark(bookmark_id):
    """Remove a bookmark. Only the owning tenant can do this."""
    bm = Bookmark.query.get_or_404(bookmark_id)
    if bm.tenant_id != current_user.id:
        abort(403)
    db.session.delete(bm)
    db.session.commit()
    flash('Bookmark removed.', 'info')
    return redirect(url_for('main.bookmarks'))


@main.route('/bookmarks/<int:bookmark_id>/note', methods=['POST'])
@login_required
def edit_bookmark_note(bookmark_id):
    """Update the personal note on a bookmark."""
    bm = Bookmark.query.get_or_404(bookmark_id)
    if bm.tenant_id != current_user.id:
        abort(403)
    form = BookmarkNoteForm(prefix=str(bookmark_id))
    if form.validate_on_submit():
        bm.personal_note = form.personal_note.data.strip()
        db.session.commit()
        flash('Note updated.', 'success')
    return redirect(url_for('main.bookmarks'))


# ===========================================================================
# ADMIN USER MANAGEMENT
# ===========================================================================

@main.route('/admin/users')
@admin_required
def admin_users():
    """
    Admin-only page: list all registered users.
    Provides Add User and Delete User functionality.
    """
    users = User.query.order_by(User.role, User.last_name).all()
    return render_template('admin_users.html', users=users)


@main.route('/admin/users/add', methods=['GET', 'POST'])
@admin_required
def admin_add_user():
    """
    Admin creates a new user with any role.
    If the password field is left blank, a temporary default is used.
    """
    form = AdminUserForm()
    if form.validate_on_submit():
        # Use provided password or fall back to a temporary default
        raw_pw = form.password.data.strip() if form.password.data else 'Temp123!'
        hashed_pw = generate_password_hash(raw_pw)

        user = User(
            first_name    = form.first_name.data.strip(),
            last_name     = form.last_name.data.strip(),
            email         = form.email.data.strip().lower(),
            password_hash = hashed_pw,
            phone         = form.phone.data.strip() if form.phone.data else None,
            address       = form.address.data.strip() if form.address.data else None,
            role          = form.role.data
        )
        db.session.add(user)
        db.session.commit()
        flash(f'User {user.full_name} ({user.role}) created.', 'success')
        return redirect(url_for('main.admin_users'))

    return render_template('admin_user_form.html', form=form,
                           title='Add User', action='add')


@main.route('/admin/users/<int:user_id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_edit_user(user_id):
    """
    Admin edits a user's details including role.
    Password update is optional.
    """
    user = User.query.get_or_404(user_id)
    form = AdminUserForm(obj=user)

    if form.validate_on_submit():
        # Check email uniqueness (excluding this user)
        existing = User.query.filter(
            User.email == form.email.data.strip().lower(),
            User.id != user.id
        ).first()
        if existing:
            flash('That email is already in use by another account.', 'danger')
        else:
            user.first_name = form.first_name.data.strip()
            user.last_name  = form.last_name.data.strip()
            user.email      = form.email.data.strip().lower()
            user.phone      = form.phone.data.strip() if form.phone.data else None
            user.address    = form.address.data.strip() if form.address.data else None
            user.role       = form.role.data
            # Only update password if a new one was provided
            if form.password.data:
                user.password_hash = generate_password_hash(form.password.data.strip())
            db.session.commit()
            flash('User updated.', 'success')
            return redirect(url_for('main.admin_users'))

    return render_template('admin_user_form.html', form=form,
                           title='Edit User', action='edit', user=user)


@main.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def admin_delete_user(user_id):
    """
    Admin deletes a user account.
    Guards:
      1. Cannot delete own account (accidental self-lockout).
      2. Cannot delete the last admin (would leave no admin in the system).
    """
    user = User.query.get_or_404(user_id)

    # Guard 1: self-deletion
    if user.id == current_user.id:
        flash('You cannot delete your own account.', 'danger')
        return redirect(url_for('main.admin_users'))

    # Guard 2: prevent deleting the last remaining admin
    if user.role == 'admin':
        admin_count = User.query.filter_by(role='admin').count()
        if admin_count <= 1:
            flash('Cannot delete the last administrator account. '
                  'Promote another user to admin first.', 'danger')
            return redirect(url_for('main.admin_users'))

    db.session.delete(user)
    db.session.commit()
    flash(f'User {user.full_name} has been deleted.', 'success')
    return redirect(url_for('main.admin_users'))
