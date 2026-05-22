# project/forms.py
# WTForms form definitions for Eco-Nest.
# Flask-WTF handles CSRF protection automatically on all forms.

from flask_wtf import FlaskForm
from wtforms import (StringField, PasswordField, TextAreaField, SelectField,
                     IntegerField, DecimalField, BooleanField, DateField,
                     SelectMultipleField, widgets, SubmitField)
from wtforms.validators import (DataRequired, Email, EqualTo, Length,
                                Optional, NumberRange, ValidationError)
from project.models import User


# ---------------------------------------------------------------------------
# Auth Forms
# ---------------------------------------------------------------------------

class RegistrationForm(FlaskForm):
    """Registration form for new users. Role defaults to 'tenant'."""
    first_name = StringField('First Name',
                             validators=[DataRequired(), Length(max=50)])
    last_name  = StringField('Last Name',
                             validators=[DataRequired(), Length(max=50)])
    email      = StringField('Email',
                             validators=[DataRequired(), Email(), Length(max=100)])
    phone      = StringField('Phone', validators=[Optional(), Length(max=20)])
    address    = StringField('Address', validators=[Optional(), Length(max=255)])
    password   = PasswordField('Password',
                               validators=[DataRequired(), Length(min=8,
                               message='Password must be at least 8 characters.')])
    confirm    = PasswordField('Confirm Password',
                               validators=[DataRequired(),
                                           EqualTo('password', message='Passwords must match.')])
    submit     = SubmitField('Register')

    def validate_email(self, field):
        """Ensure the email address is not already registered."""
        if User.query.filter_by(email=field.data.lower()).first():
            raise ValidationError('That email is already registered. Please log in.')


class LoginForm(FlaskForm):
    """Login form with email and password."""
    email    = StringField('Email',    validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit   = SubmitField('Log In')


# ---------------------------------------------------------------------------
# Property Forms
# ---------------------------------------------------------------------------

# Helper widget for rendering multi-checkbox fields
class MultiCheckboxField(SelectMultipleField):
    """A SelectMultipleField rendered as individual checkboxes."""
    widget       = widgets.ListWidget(prefix_label=False)
    option_widget = widgets.CheckboxInput()


class PropertyForm(FlaskForm):
    """
    Form for creating or editing a property listing.
    Used by both landlords (own properties) and admins (all properties).
    """
    title           = StringField('Title',
                                  validators=[DataRequired(), Length(max=120)])
    description     = TextAreaField('Description', validators=[Optional()])
    address         = StringField('Street Address',
                                  validators=[DataRequired(), Length(max=200)])
    city            = StringField('City',
                                  validators=[DataRequired(), Length(max=80)])
    state           = StringField('State / Territory',
                                  validators=[DataRequired(), Length(max=20)])
    price_per_week  = DecimalField('Price per Week ($)',
                                   validators=[DataRequired(), NumberRange(min=1)])
    bedrooms        = IntegerField('Bedrooms',
                                   validators=[Optional(), NumberRange(min=0)])
    bathrooms       = IntegerField('Bathrooms',
                                   validators=[Optional(), NumberRange(min=1)])
    car_spaces      = IntegerField('Car Spaces',
                                   validators=[Optional(), NumberRange(min=0)])
    property_type   = SelectField('Property Type',
                                  choices=[('House',     'House'),
                                           ('Apartment', 'Apartment'),
                                           ('Townhouse', 'Townhouse'),
                                           ('Studio',    'Studio'),
                                           ('Other',     'Other')])
    lease_term      = StringField('Lease Term (e.g. 12 months)',
                                  validators=[Optional(), Length(max=50)])
    pets_allowed    = BooleanField('Pets Allowed')
    energy_rating   = SelectField('Energy Rating',
                                  choices=[('A', 'A'), ('B', 'B'), ('C', 'C'),
                                           ('D', 'D'), ('E', 'E')])
    eco_score       = IntegerField('Eco-Score (0–100)',
                                   validators=[Optional(), NumberRange(min=0, max=100)])
    availability    = DateField('Available From', validators=[Optional()])
    main_image_url  = StringField('Image Path (relative to static/)',
                                  validators=[Optional(), Length(max=255)])
    agreement_doc   = StringField('Rental Agreement Path',
                                  validators=[Optional(), Length(max=255)])
    energy_cert_doc = StringField('Energy Certificate Path',
                                  validators=[Optional(), Length(max=255)])
    # Features are loaded dynamically in the view using feature IDs
    features        = MultiCheckboxField('Sustainable Features', coerce=int)
    submit          = SubmitField('Save Property')


# ---------------------------------------------------------------------------
# Tenant Interaction Forms
# ---------------------------------------------------------------------------

class EnquiryForm(FlaskForm):
    """Submit a text enquiry about a property."""
    message = TextAreaField('Your Message',
                            validators=[DataRequired(), Length(min=10, max=1000)])
    submit  = SubmitField('Send Enquiry')


class OfferForm(FlaskForm):
    """Submit a rental offer with a proposed rent and move-in date."""
    proposed_rent = DecimalField('Proposed Weekly Rent ($)',
                                 validators=[DataRequired(), NumberRange(min=1)])
    move_in_date  = DateField('Preferred Move-in Date', validators=[DataRequired()])
    message       = TextAreaField('Additional Message (optional)', validators=[Optional()])
    submit        = SubmitField('Submit Offer')


class InspectionForm(FlaskForm):
    """Request a property inspection."""
    preferred_date = DateField('Preferred Date', validators=[DataRequired()])
    message        = TextAreaField('Notes / Time Preference', validators=[Optional()])
    submit         = SubmitField('Request Inspection')


class BookmarkNoteForm(FlaskForm):
    """Inline form to add or edit a personal note on a bookmark."""
    personal_note = TextAreaField('Personal Note', validators=[Optional(), Length(max=500)])
    submit        = SubmitField('Save Note')


# ---------------------------------------------------------------------------
# Admin User Management Forms
# ---------------------------------------------------------------------------

class AdminUserForm(FlaskForm):
    """
    Admin-only form to create or edit a user account.
    Includes role selection (restricted to admin pages only).
    """
    first_name = StringField('First Name',
                             validators=[DataRequired(), Length(max=50)])
    last_name  = StringField('Last Name',
                             validators=[DataRequired(), Length(max=50)])
    email      = StringField('Email',
                             validators=[DataRequired(), Email(), Length(max=100)])
    phone      = StringField('Phone', validators=[Optional(), Length(max=20)])
    address    = StringField('Address', validators=[Optional(), Length(max=255)])
    role       = SelectField('Role',
                             choices=[('tenant',   'Tenant'),
                                      ('landlord', 'Landlord'),
                                      ('admin',    'Admin')])
    # Password is optional when editing; if blank, keep existing password
    password   = PasswordField('Password (leave blank to keep existing)',
                               validators=[Optional(), Length(min=8)])
    submit     = SubmitField('Save User')


# ---------------------------------------------------------------------------
# Status Update Forms (landlord dashboard)
# ---------------------------------------------------------------------------

class EnquiryStatusForm(FlaskForm):
    """Quick status update dropdown for an enquiry."""
    status = SelectField('Status',
                         choices=[('new',       'New'),
                                  ('responded', 'Responded'),
                                  ('closed',    'Closed')])
    submit = SubmitField('Update')


class OfferStatusForm(FlaskForm):
    """Quick status update dropdown for an offer."""
    status = SelectField('Status',
                         choices=[('pending',  'Pending'),
                                  ('accepted', 'Accepted'),
                                  ('rejected', 'Rejected')])
    submit = SubmitField('Update')
