"""
Quickpack Inventory System
A comprehensive inventory management system for Quickpack Limited

Features:
- Role-based access control (Admin, Manager, Operator, Viewer)
- Material entry management with validation
- Master data management (Materials, Machines, GSM/Grades)
- Automatic calculations (daily/monthly totals)
- Comprehensive reporting (Daily, Monthly, Audit)
- Security features (password hashing, audit trails)
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta, timezone
from functools import wraps
from sqlalchemy import func, extract
import os
import json
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

# ============================================================================
# APPLICATION CONFIGURATION
# ============================================================================

def _utcnow():
    """Return current UTC time as a naive datetime (for DB compatibility)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


_secret_key = os.environ.get('SECRET_KEY')
if not _secret_key:
    raise RuntimeError(
        "SECRET_KEY is not set. Add SECRET_KEY=<random-hex> to your .env file before starting."
    )

app = Flask(__name__)
app.config['SECRET_KEY'] = _secret_key
app.config['WTF_CSRF_SECRET_KEY'] = _secret_key
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=8)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = os.environ.get('FLASK_ENV', 'production') != 'development'
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024

db = SQLAlchemy(app)
migrate = Migrate(app, db)

# CSRF protection — validates token on every POST/PUT/DELETE request
csrf = CSRFProtect(app)

# Rate limiter — in-memory store (swap storage_uri for Redis in multi-worker deployments)
limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    default_limits=[],
    storage_uri="memory://",
)


@app.template_filter('comma')
def comma_filter(value):
    """Format a number with commas and no decimals: 12345 -> 12,345"""
    try:
        return "{:,.0f}".format(float(value))
    except (ValueError, TypeError):
        return value


@app.template_filter('human_date')
def human_date_filter(value):
    """Format a date/datetime as '03 Jul 2026' — the app-wide date style."""
    try:
        return value.strftime('%d %b %Y')
    except AttributeError:
        return value or '—'


@app.template_filter('human_dt')
def human_dt_filter(value):
    """Format a datetime as '03 Jul 2026 14:30' — the app-wide datetime style."""
    try:
        return value.strftime('%d %b %Y %H:%M')
    except AttributeError:
        return value or '—'


@app.template_filter('format_kg')
def format_kg_filter(value):
    """Format kg weight with commas and no decimals: 1523 -> 1,523.
    Note: does NOT convert units — input and output are both kg."""
    try:
        return "{:,.0f}".format(float(value))
    except (ValueError, TypeError):
        return value


@app.template_global('pagination_window')
def pagination_window(current_page, total_pages, window=2):
    """Return a condensed list of page numbers/ellipsis markers to render in
    pagination controls, e.g. [1, '…', 4, 5, 6, '…', 42].

    Some tables (Approved/Rejected reel history) accumulate rows indefinitely,
    so total_pages can grow into the dozens or hundreds. Rendering every page
    number in that case overflows the pagination bar and breaks the layout.
    This always keeps the first page, last page, and a small window around the
    current page, collapsing the rest into an ellipsis.
    """
    if total_pages <= 1:
        return [1]
    pages = {1, total_pages}
    for p in range(current_page - window, current_page + window + 1):
        if 1 <= p <= total_pages:
            pages.add(p)
    ordered = sorted(pages)
    result = []
    prev = None
    for p in ordered:
        if prev is not None and p - prev > 1:
            result.append('…')
        result.append(p)
        prev = p
    return result


# ============================================================================
# DOMAIN CONSTANTS
# ============================================================================

class ReelStatus:
    """Valid values for Reel.status — use these instead of bare strings."""
    IN_INVENTORY     = 'in_inventory'
    IN_PRODUCTION    = 'in_production'
    CONSUMED         = 'consumed'
    PENDING_APPROVAL = 'pending_approval'
    PENDING_RETURN   = 'pending_return'
    NEEDS_REVISION   = 'needs_revision'
    REJECTED         = 'rejected'
    ALL = (IN_INVENTORY, IN_PRODUCTION, CONSUMED, PENDING_APPROVAL, PENDING_RETURN, NEEDS_REVISION, REJECTED)


class MovementType:
    """Valid values for ReelMovement.movement_type — use these instead of bare strings."""
    RECEIVED                  = 'received'
    SENT_TO_PRODUCTION        = 'sent_to_production'
    RETURNED_FROM_PRODUCTION  = 'returned_from_production'
    CONSUMED                  = 'consumed'
    PENDING_RETURN_PRODUCTION = 'pending_return_production'
    ALL = (RECEIVED, SENT_TO_PRODUCTION, RETURNED_FROM_PRODUCTION,
           CONSUMED, PENDING_RETURN_PRODUCTION)


# ============================================================================
# DATABASE MODELS
# ============================================================================

class User(db.Model):
    """User model for authentication and authorization"""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # admin, manager, operator
    email = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=_utcnow)
    last_login = db.Column(db.DateTime)

    # Relationships
    entries = db.relationship('MaterialEntry', backref='entered_by_user', lazy=True, foreign_keys='MaterialEntry.entered_by')
    audit_logs = db.relationship('AuditLog', backref='user', lazy=True)

    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify password"""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username} ({self.role})>'


class MaterialType(db.Model):
    """Material Type master data (Kraft Liner, White Kraft, Flutting, Test Liner)"""
    __tablename__ = 'material_type'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=_utcnow)

    # Relationships
    entries = db.relationship('MaterialEntry', backref='material_type', lazy=True)

    def __repr__(self):
        return f'<MaterialType {self.name}>'


class Vendor(db.Model):
    """Vendor master data"""
    __tablename__ = 'vendor'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=_utcnow)

    # Relationships
    entries = db.relationship('MaterialEntry', backref='vendor', lazy=True)

    def __repr__(self):
        return f'<Vendor {self.name}>'


class Machine(db.Model):
    """Machine/Production Line master data"""
    __tablename__ = 'machine'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    line_number = db.Column(db.String(20))
    capacity = db.Column(db.Float)  # Optional capacity tracking
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=_utcnow)

    def __repr__(self):
        return f'<Machine {self.name}>'


class GSMGrade(db.Model):
    """GSM/Grade master data for quality tracking"""
    __tablename__ = 'gsm_grade'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    gsm_value = db.Column(db.Float)  # GSM measurement
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=_utcnow)

    # Relationships
    entries = db.relationship('MaterialEntry', backref='grade', lazy=True)

    def __repr__(self):
        return f'<GSMGrade {self.name}>'


class ReelWidth(db.Model):
    """Reel width master data — defines the standard widths available when adding reels."""
    __tablename__ = 'reel_width'

    id = db.Column(db.Integer, primary_key=True)
    width_mm = db.Column(db.Float, unique=True, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=_utcnow)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow)

    def __repr__(self):
        return f'<ReelWidth {self.width_mm}mm>'


class MaterialEntry(db.Model):
    """LEGACY - Main table for material entries (kept for historical data)"""
    __tablename__ = 'material_entry'

    id = db.Column(db.Integer, primary_key=True)
    entry_date = db.Column(db.Date, nullable=False, default=lambda: datetime.now(timezone.utc).date())

    # Foreign keys
    material_type_id = db.Column(db.Integer, db.ForeignKey('material_type.id'), nullable=False)
    vendor_id = db.Column(db.Integer, db.ForeignKey('vendor.id'), nullable=False)
    grade_id = db.Column(db.Integer, db.ForeignKey('gsm_grade.id'), nullable=False)  # GSM
    entered_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # Entry data
    reel_width = db.Column(db.Float, nullable=False)  # Material Medium (780, 800, 820, etc.)
    quantity = db.Column(db.Float, nullable=False)
    notes = db.Column(db.Text)

    # Metadata
    created_at = db.Column(db.DateTime, default=_utcnow)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow)

    def __repr__(self):
        return f'<MaterialEntry {self.material_type.name} - {self.quantity} on {self.entry_date}>'

    def can_edit(self, user_id, user_role):
        """Check if user can edit this entry"""
        if user_role == 'admin':
            return True
        if user_role == 'manager':
            days_old = (_utcnow() - self.created_at).days
            return days_old <= 7
        return False


class Reel(db.Model):
    """Individual reel tracking - the core unit of inventory"""
    __tablename__ = 'reel'
    __table_args__ = (
        db.Index('ix_reel_status',        'status'),
        db.Index('ix_reel_vendor',        'vendor_id'),
        db.Index('ix_reel_material_type', 'material_type_id'),
        db.Index('ix_reel_date_received', 'date_received'),
        db.Index('ix_reel_grade',         'grade_id'),
    )

    id = db.Column(db.Integer, primary_key=True)

    # Reel identifiers
    reel_id_number = db.Column(db.String(100), unique=True, nullable=False)  # Unique tracking ID

    # Material properties (foreign keys to existing master data)
    vendor_id = db.Column(db.Integer, db.ForeignKey('vendor.id'), nullable=False)
    material_type_id = db.Column(db.Integer, db.ForeignKey('material_type.id'), nullable=False)
    grade_id = db.Column(db.Integer, db.ForeignKey('gsm_grade.id'), nullable=False)
    reel_width = db.Column(db.Float, nullable=False)  # Paper size in mm

    # Weight tracking
    initial_weight = db.Column(db.Float, nullable=False)  # Weight when received (kg)
    current_weight = db.Column(db.Float, nullable=False)  # Current remaining weight (kg)

    # Lifecycle state: ReelStatus.IN_INVENTORY, ReelStatus.IN_PRODUCTION, 'consumed'
    # Lifecycle state — use ReelStatus constants, not bare strings
    status = db.Column(db.String(20), nullable=False, default=ReelStatus.IN_INVENTORY)

    # Current production assignment (only set when in_production)
    current_machine_id = db.Column(db.Integer, db.ForeignKey('machine.id'), nullable=True)

    # Invoice details
    invoice_number = db.Column(db.String(100), nullable=True)
    invoice_date = db.Column(db.Date, nullable=True)

    # Tracking metadata
    date_received = db.Column(db.Date, nullable=False)
    received_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    notes = db.Column(db.Text)

    # Operator edit tracking — operators may edit their reel once while pending
    operator_edit_count = db.Column(db.Integer, default=0, nullable=False)

    # Rejection details — stored when an admin/manager rejects a pending reel
    rejection_reason = db.Column(db.Text, nullable=True)

    # Timestamps
    created_at = db.Column(db.DateTime, default=_utcnow)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow)

    # Relationships
    vendor = db.relationship('Vendor', backref=db.backref('reels', lazy=True))
    material_type = db.relationship('MaterialType', backref=db.backref('reels', lazy=True))
    grade = db.relationship('GSMGrade', backref=db.backref('reels', lazy=True))
    current_machine = db.relationship('Machine', backref=db.backref('active_reels', lazy=True))
    received_by_user = db.relationship('User', backref=db.backref('reels_received', lazy=True))
    movements = db.relationship('ReelMovement', backref='reel', lazy=True,
                                order_by='ReelMovement.timestamp.desc()')

    def __repr__(self):
        return f'<Reel {self.reel_id_number} ({self.status})>'

    def can_edit(self, user_id, user_role):
        """Check if user can edit this reel."""
        if user_role == 'admin':
            return True
        if user_role == 'manager':
            days_old = (_utcnow() - self.created_at).days
            return days_old <= 7
        if user_role == 'operator':
            # Operators may edit their own reel once while PENDING_APPROVAL,
            # again after a NEEDS_REVISION request, or freely when REJECTED
            if self.received_by != user_id:
                return False
            if self.status == ReelStatus.NEEDS_REVISION:
                return True
            if self.status == ReelStatus.REJECTED:
                return True
            if self.status == ReelStatus.PENDING_APPROVAL and self.operator_edit_count == 0:
                return True
        return False


class ReelMovement(db.Model):
    """Tracks every state change in a reel's lifecycle"""
    __tablename__ = 'reel_movement'
    __table_args__ = (
        db.Index('ix_reel_movement_reel_id',       'reel_id'),
        db.Index('ix_reel_movement_timestamp',     'timestamp'),
        db.Index('ix_reel_movement_movement_type', 'movement_type'),
    )

    id = db.Column(db.Integer, primary_key=True)
    reel_id = db.Column(db.Integer, db.ForeignKey('reel.id'), nullable=False)

    # Movement type — use MovementType constants, not bare strings
    movement_type = db.Column(db.String(30), nullable=False)

    # Weight snapshot at time of movement
    weight_before = db.Column(db.Float, nullable=False)
    weight_after = db.Column(db.Float, nullable=False)
    weight_used = db.Column(db.Float, default=0.0)  # Weight consumed (only for returns)

    # Production context (only for production-related movements)
    machine_id = db.Column(db.Integer, db.ForeignKey('machine.id'), nullable=True)

    # Who and when
    performed_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=_utcnow, nullable=False)

    # Optional notes
    notes = db.Column(db.Text)

    # Relationships
    machine = db.relationship('Machine', backref=db.backref('movements', lazy=True))
    performed_by_user = db.relationship('User', backref=db.backref('movements', lazy=True))

    def __repr__(self):
        return f'<ReelMovement {self.movement_type} on Reel#{self.reel_id}>'


class AuditLog(db.Model):
    """Audit trail for all changes"""
    __tablename__ = 'audit_log'

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=_utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action = db.Column(db.String(20), nullable=False)  # CREATE, UPDATE, DELETE
    table_name = db.Column(db.String(50), nullable=False)
    record_id = db.Column(db.Integer)
    old_value = db.Column(db.Text)
    new_value = db.Column(db.Text)
    description = db.Column(db.Text)

    def __repr__(self):
        return f'<AuditLog {self.action} on {self.table_name} by User#{self.user_id}>'


class Notification(db.Model):
    """In-app notifications for users (approvals, rejections, revisit requests)."""
    __tablename__ = 'notification'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notif_type = db.Column(db.String(30), nullable=False)
    related_id = db.Column(db.Integer, nullable=True)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=_utcnow)

    recipient = db.relationship('User', backref=db.backref('notifications', lazy=True))

    def __repr__(self):
        return f'<Notification {self.notif_type} for User#{self.user_id}>'


class PendingMasterData(db.Model):
    """Operator-submitted suggestions for new vendors, material types, or GSM grades."""
    __tablename__ = 'pending_master_data'

    id = db.Column(db.Integer, primary_key=True)
    data_type = db.Column(db.String(20), nullable=False)   # 'vendor' | 'material_type' | 'grade'
    name = db.Column(db.String(100), nullable=False)
    gsm_value = db.Column(db.Float, nullable=True)         # only for grade type
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='pending', nullable=False)   # pending | approved | rejected
    rejection_reason = db.Column(db.Text, nullable=True)
    submitted_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    reviewed_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow)

    submitter = db.relationship('User', foreign_keys=[submitted_by],
                                backref=db.backref('master_data_suggestions', lazy=True))
    reviewer = db.relationship('User', foreign_keys=[reviewed_by])

    def __repr__(self):
        return f'<PendingMasterData {self.data_type}:{self.name} ({self.status})>'


# ============================================================================
# AUTHENTICATION & AUTHORIZATION
# ============================================================================

def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        # Keep session role in sync with database
        user = User.query.get(session['user_id'])
        if not user or not user.is_active:
            session.clear()
            flash('Your account has been deactivated.', 'warning')
            return redirect(url_for('login'))
        session['role'] = user.role
        session['full_name'] = user.full_name
        return f(*args, **kwargs)
    return decorated_function


def role_required(*roles):
    """Decorator to require specific role(s)"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('login'))

            user = User.query.get(session['user_id'])
            if not user or user.role not in roles:
                flash('You do not have permission to access this page.', 'danger')
                if user and user.role == 'manager':
                    return redirect(url_for('approvals'))
                elif user and user.role == 'operator':
                    return redirect(url_for('add_reel'))
                return redirect(url_for('dashboard'))

            return f(*args, **kwargs)
        return decorated_function
    return decorator


def create_notification(user_id, title, message, notif_type, related_id=None):
    """Queue an in-app notification for a user. Caller must commit the session."""
    n = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notif_type=notif_type,
        related_id=related_id
    )
    db.session.add(n)


@app.context_processor
def inject_rejected_count():
    """Inject rejected_reel_count into every template for the operator nav badge."""
    if session.get('role') == 'operator' and session.get('user_id'):
        count = Reel.query.filter_by(
            received_by=session['user_id'],
            status=ReelStatus.REJECTED
        ).count()
        return {'rejected_reel_count': count}
    return {'rejected_reel_count': 0}


@app.context_processor
def inject_my_pending_count():
    """Inject the operator's count of own pending items for the Notifications nav badge.

    Counts the operator's reels awaiting approval and their pending master-data
    suggestions — i.e. items that are still waiting on an admin/manager decision.
    """
    if session.get('role') == 'operator' and session.get('user_id'):
        uid = session['user_id']
        reel_pending = Reel.query.filter(
            Reel.received_by == uid,
            Reel.status.in_([ReelStatus.PENDING_APPROVAL, ReelStatus.NEEDS_REVISION])
        ).count()
        md_pending = PendingMasterData.query.filter_by(
            submitted_by=uid, status='pending'
        ).count()
        return {'my_pending_count': reel_pending + md_pending}
    return {'my_pending_count': 0}


def log_audit(action, table_name, record_id=None, old_value=None, new_value=None, description=None):
    """Log an audit trail entry.

    old_value / new_value should be dicts or JSON-serialisable types.
    They are stored as JSON strings so the log can be queried and diffed
    programmatically. Passing a plain string is also accepted.
    """
    if 'user_id' in session:
        def _serialise(v):
            if v is None:
                return None
            if isinstance(v, str):
                return v
            try:
                return json.dumps(v)
            except (TypeError, ValueError):
                return str(v)

        audit = AuditLog(
            user_id=session['user_id'],
            action=action,
            table_name=table_name,
            record_id=record_id,
            old_value=_serialise(old_value),
            new_value=_serialise(new_value),
            description=description
        )
        db.session.add(audit)


def get_user_activity(user_id):
    """Build a merged, newest-first activity timeline for one user.

    Pulls together everything tied to that user's account across the
    system (material entries, reel receipts, reel movements, master-data
    approvals, and their own audit log rows) so an admin can review an
    inactive user's full history in one place.
    """
    events = []

    for entry in MaterialEntry.query.filter_by(entered_by=user_id).all():
        events.append({
            'timestamp': entry.created_at,
            'type': 'Material Entry',
            'description': f'Logged {entry.quantity} of {entry.material_type.name} on {entry.entry_date}'
        })

    for reel in Reel.query.filter_by(received_by=user_id).all():
        events.append({
            'timestamp': reel.created_at,
            'type': 'Reel Received',
            'description': f'Received reel {reel.reel_id_number} ({reel.initial_weight} kg) on {reel.date_received}'
        })

    for movement in ReelMovement.query.filter_by(performed_by=user_id).all():
        events.append({
            'timestamp': movement.timestamp,
            'type': 'Reel Movement',
            'description': f'{movement.movement_type} on Reel #{movement.reel_id} '
                            f'({movement.weight_before} kg → {movement.weight_after} kg)'
        })

    for pmd in PendingMasterData.query.filter_by(submitted_by=user_id).all():
        events.append({
            'timestamp': pmd.created_at,
            'type': 'Master Data Submitted',
            'description': f'Submitted {pmd.data_type} "{pmd.name}" ({pmd.status})'
        })

    for pmd in PendingMasterData.query.filter(PendingMasterData.reviewed_by == user_id).all():
        events.append({
            'timestamp': pmd.reviewed_at,
            'type': 'Master Data Reviewed',
            'description': f'Reviewed {pmd.data_type} "{pmd.name}" → {pmd.status}'
        })

    for log in AuditLog.query.filter_by(user_id=user_id).all():
        events.append({
            'timestamp': log.timestamp,
            'type': f'Audit: {log.action}',
            'description': log.description or f'{log.action} on {log.table_name} #{log.record_id}'
        })

    events = [e for e in events if e['timestamp'] is not None]
    events.sort(key=lambda e: e['timestamp'], reverse=True)
    return events


# ============================================================================
# AUTHENTICATION ROUTES
# ============================================================================

@app.route('/')
def index():
    """Redirect to dashboard or login"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute", methods=["POST"])
def login():
    """User login. POST requests are rate-limited to 5 attempts/minute per IP."""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password) and user.is_active:
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            session['full_name'] = user.full_name
            session.permanent = True

            # Update last login
            user.last_login = _utcnow()
            db.session.commit()

            flash(f'Welcome back, {user.full_name}!', 'success')
            if user.role == 'admin':
                return redirect(url_for('dashboard'))
            elif user.role == 'manager':
                return redirect(url_for('approvals'))
            else:
                return redirect(url_for('add_reel'))
        else:
            flash('Invalid username or password.', 'danger')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    """User logout"""
    username = session.get('username', 'User')
    session.clear()
    flash(f'Goodbye, {username}!', 'info')
    return redirect(url_for('login'))


# ============================================================================
# DASHBOARD
# ============================================================================

@app.route('/dashboard')
@role_required('admin')
def dashboard():
    """Main dashboard with reel-based statistics"""
    today = _utcnow().date()

    # Reel counts by status
    reels_in_inventory = Reel.query.filter_by(status=ReelStatus.IN_INVENTORY).count()
    reels_in_production = Reel.query.filter_by(status=ReelStatus.IN_PRODUCTION).count()

    # Weight summaries
    weight_in_inventory = db.session.query(func.sum(Reel.current_weight))\
        .filter(Reel.status == ReelStatus.IN_INVENTORY).scalar() or 0
    weight_in_production = db.session.query(func.sum(Reel.current_weight))\
        .filter(Reel.status == ReelStatus.IN_PRODUCTION).scalar() or 0

    # Recent movements (last 10) with optional filters
    filter_vendor_id = request.args.get('vendor_id')
    filter_material_type_id = request.args.get('material_type_id')
    filter_grade_id = request.args.get('grade_id')

    recent_query = ReelMovement.query.join(Reel)
    if filter_vendor_id:
        recent_query = recent_query.filter(Reel.vendor_id == int(filter_vendor_id))
    if filter_material_type_id:
        recent_query = recent_query.filter(Reel.material_type_id == int(filter_material_type_id))
    if filter_grade_id:
        recent_query = recent_query.filter(Reel.grade_id == int(filter_grade_id))

    recent_movements = recent_query\
        .order_by(ReelMovement.timestamp.desc())\
        .limit(10)\
        .all()

    # --- Daily utilization chart (current month) ---
    # Shows daily: weight sent to production, weight returned/consumed, and utilization %
    first_of_month = today.replace(day=1)
    start_of_month = datetime.combine(first_of_month, datetime.min.time())

    total_inventory_weight = db.session.query(
        func.sum(Reel.initial_weight)
    ).scalar() or 1  # avoid div by zero

    # Weight sent to production per day
    daily_sent_raw = db.session.query(
        func.date(ReelMovement.timestamp).label('date'),
        func.sum(ReelMovement.weight_before).label('weight_sent')
    ).filter(
        ReelMovement.movement_type == MovementType.SENT_TO_PRODUCTION,
        ReelMovement.timestamp >= start_of_month
    ).group_by(func.date(ReelMovement.timestamp)).all()
    daily_sent = {str(r.date): float(r.weight_sent or 0) for r in daily_sent_raw}

    # Weight used (returned + consumed) per day
    daily_used_raw = db.session.query(
        func.date(ReelMovement.timestamp).label('date'),
        func.sum(ReelMovement.weight_used).label('weight_used')
    ).filter(
        ReelMovement.movement_type.in_([MovementType.RETURNED_FROM_PRODUCTION, MovementType.CONSUMED]),
        ReelMovement.timestamp >= start_of_month
    ).group_by(func.date(ReelMovement.timestamp)).all()
    daily_used = {str(r.date): float(r.weight_used or 0) for r in daily_used_raw}

    # Reels in production count per day (from sent movements)
    daily_prod_count_raw = db.session.query(
        func.date(ReelMovement.timestamp).label('date'),
        func.count(ReelMovement.id).label('count')
    ).filter(
        ReelMovement.movement_type == MovementType.SENT_TO_PRODUCTION,
        ReelMovement.timestamp >= start_of_month
    ).group_by(func.date(ReelMovement.timestamp)).all()
    daily_prod_count = {str(r.date): int(r.count) for r in daily_prod_count_raw}

    # Combine into daily_data: (date, weight_sent, weight_used, utilization_pct)
    all_dates = sorted(set(list(daily_sent.keys()) + list(daily_used.keys())))
    daily_utilization = []
    for d in all_dates:
        sent = daily_sent.get(d, 0)
        used = daily_used.get(d, 0)
        count = daily_prod_count.get(d, 0)
        pct = round((used / total_inventory_weight) * 100, 2) if total_inventory_weight > 0 else 0
        daily_utilization.append((d, sent, used, pct, count))

    # --- Monthly chart: reels received per month (last 6 months) ---
    six_months_ago = (today.replace(day=1) - timedelta(days=1)).replace(day=1)
    for _ in range(4):
        six_months_ago = (six_months_ago - timedelta(days=1)).replace(day=1)
    # six_months_ago is now 1st of the month 5 months back (6 months total incl. current)

    monthly_data_raw = db.session.query(
        func.strftime('%Y-%m', Reel.date_received).label('month'),
        func.count(Reel.id).label('count'),
        func.sum(Reel.initial_weight).label('weight')
    ).filter(
        Reel.date_received >= six_months_ago
    ).group_by(
        func.strftime('%Y-%m', Reel.date_received)
    ).order_by(
        func.strftime('%Y-%m', Reel.date_received)
    ).all()
    monthly_data = [
        (str(row.month), int(row.count), float(row.weight or 0))
        for row in monthly_data_raw
    ]

    # Material type distribution (current inventory)
    material_distribution_raw = db.session.query(
        MaterialType.name,
        func.sum(Reel.current_weight).label('total')
    ).join(Reel).filter(
        Reel.status == ReelStatus.IN_INVENTORY
    ).group_by(MaterialType.name).all()
    material_distribution = [(row[0], float(row[1]) if row[1] else 0) for row in material_distribution_raw]

    # --- Vendor reel count (grouped bar: in_inventory vs in_production vs consumed) ---
    vendor_reel_raw = db.session.query(
        Vendor.name.label('vendor'),
        Reel.status,
        func.count(Reel.id).label('count')
    ).join(Vendor, Reel.vendor_id == Vendor.id).group_by(
        Vendor.name, Reel.status
    ).order_by(Vendor.name).all()

    vendor_names_set = []
    vendor_reel_map = {}
    for r in vendor_reel_raw:
        if r.vendor not in vendor_reel_map:
            vendor_reel_map[r.vendor] = {ReelStatus.IN_INVENTORY: 0, ReelStatus.IN_PRODUCTION: 0, ReelStatus.CONSUMED: 0,
                                           ReelStatus.PENDING_APPROVAL: 0, ReelStatus.PENDING_RETURN: 0}
            vendor_names_set.append(r.vendor)
        vendor_reel_map[r.vendor][r.status] = int(r.count)

    vendor_chart_data = {
        'labels': vendor_names_set,
        ReelStatus.IN_INVENTORY: [vendor_reel_map[v][ReelStatus.IN_INVENTORY] for v in vendor_names_set],
        ReelStatus.IN_PRODUCTION: [vendor_reel_map[v][ReelStatus.IN_PRODUCTION] for v in vendor_names_set],
        'consumed': [vendor_reel_map[v][ReelStatus.CONSUMED] for v in vendor_names_set],
    }

    # Filter data for recent movements dropdowns
    filter_vendors = Vendor.query.filter_by(is_active=True).order_by(Vendor.name).all()
    filter_material_types = MaterialType.query.filter_by(is_active=True).order_by(MaterialType.name).all()
    filter_grades = GSMGrade.query.filter_by(is_active=True).order_by(GSMGrade.gsm_value).all()

    # --- Production Turnaround ---
    now_dt = _utcnow()

    # 1. Reels currently in production: how long they've been out
    current_prod_reels = Reel.query.filter_by(status=ReelStatus.IN_PRODUCTION).all()
    in_production_turnaround = []
    for reel in current_prod_reels:
        sent_mov = ReelMovement.query.filter_by(
            reel_id=reel.id, movement_type=MovementType.SENT_TO_PRODUCTION
        ).order_by(ReelMovement.timestamp.desc()).first()
        if sent_mov:
            delta = now_dt - sent_mov.timestamp
            days = delta.days
            hours = delta.seconds // 3600
            in_production_turnaround.append({
                'reel': reel,
                'sent_at': sent_mov.timestamp,
                'days': days,
                'hours': hours,
            })
    in_production_turnaround.sort(key=lambda x: x['days'] * 24 + x['hours'], reverse=True)
    in_production_turnaround = in_production_turnaround[:15]

    # 2. Completed turnarounds: last 15 returned/consumed reels
    return_movements = ReelMovement.query.filter(
        ReelMovement.movement_type.in_([MovementType.RETURNED_FROM_PRODUCTION, MovementType.CONSUMED])
    ).order_by(ReelMovement.timestamp.desc()).limit(15).all()

    completed_turnaround = []
    for ret_mov in return_movements:
        # Find the matching sent_to_production before this return
        sent_mov = ReelMovement.query.filter(
            ReelMovement.reel_id == ret_mov.reel_id,
            ReelMovement.movement_type == MovementType.SENT_TO_PRODUCTION,
            ReelMovement.timestamp < ret_mov.timestamp
        ).order_by(ReelMovement.timestamp.desc()).first()
        if sent_mov:
            delta = ret_mov.timestamp - sent_mov.timestamp
            days = delta.days
            hours = delta.seconds // 3600
            completed_turnaround.append({
                'reel': ret_mov.reel,
                'sent_at': sent_mov.timestamp,
                'returned_at': ret_mov.timestamp,
                'action': ret_mov.movement_type,
                'weight_used': ret_mov.weight_used,
                'days': days,
                'hours': hours,
            })

    # 3. Average turnaround
    avg_turnaround_hours = 0
    if completed_turnaround:
        total_hours = sum(t['days'] * 24 + t['hours'] for t in completed_turnaround)
        avg_turnaround_hours = total_hours / len(completed_turnaround)

    return render_template('dashboard.html',
                         reels_in_inventory=reels_in_inventory,
                         reels_in_production=reels_in_production,
                         weight_in_inventory=weight_in_inventory,
                         weight_in_production=weight_in_production,
                         recent_movements=recent_movements,
                         daily_utilization=daily_utilization,
                         monthly_data=monthly_data,
                         material_distribution=material_distribution,
                         vendor_chart_data=vendor_chart_data,
                         filter_vendors=filter_vendors,
                         filter_material_types=filter_material_types,
                         filter_grades=filter_grades,
                         in_production_turnaround=in_production_turnaround,
                         completed_turnaround=completed_turnaround,
                         avg_turnaround_hours=avg_turnaround_hours)


# ============================================================================
# LEGACY - MATERIAL ENTRY ROUTES (Removed - replaced by Reel routes)
# ============================================================================


# ============================================================================
# REEL INVENTORY ROUTES
# ============================================================================

# Common reel widths for dropdowns
REEL_WIDTHS = [780, 800, 820, 850, 900, 910, 950, 1000, 1015, 1050, 1070, 1100,
               1120, 1150, 1170, 1200, 1250, 1270, 1300, 1320, 1350, 1370, 1400,
               1450, 1500, 1800, 1850, 2000, 2330, 2450, 2500]

# Common GSM values for grade suggestion boxes
GSM_VALUES = [60, 70, 75, 80, 85, 90, 95, 100, 105, 110, 115, 120, 125,
              130, 135, 140, 150, 160, 165, 175, 200, 225, 250, 300]


@app.route('/reels')
@login_required
def reels():
    """View all reels with filters"""
    status = request.args.get('status')
    vendor_id = request.args.get('vendor_id')
    material_type_id = request.args.get('material_type_id')
    grade_id = request.args.get('grade_id')
    reel_width_filter = request.args.get('reel_width', '').strip()
    weight_min = request.args.get('weight_min', '').strip()
    weight_max = request.args.get('weight_max', '').strip()
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    invoice_search = request.args.get('invoice_number', '').strip()
    reel_id_search = request.args.get('reel_id_number', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 50

    query = Reel.query

    # Hide consumed reels by default unless a status filter is explicitly set
    hide_consumed = not status
    if status:
        query = query.filter(Reel.status == status)
    else:
        query = query.filter(Reel.status != ReelStatus.CONSUMED)

    if vendor_id:
        query = query.filter(Reel.vendor_id == int(vendor_id))
    if material_type_id:
        query = query.filter(Reel.material_type_id == int(material_type_id))
    if grade_id:
        query = query.filter(Reel.grade_id == int(grade_id))
    if reel_width_filter:
        query = query.filter(Reel.reel_width == float(reel_width_filter))
    if weight_min:
        query = query.filter(Reel.current_weight >= float(weight_min))
    if weight_max:
        query = query.filter(Reel.current_weight <= float(weight_max))
    if invoice_search:
        query = query.filter(Reel.invoice_number.ilike(f'%{invoice_search}%'))
    if reel_id_search:
        query = query.filter(Reel.reel_id_number.ilike(f'%{reel_id_search}%'))

    # For consumed reels, filter by consumption date; otherwise by date_received
    if date_from or date_to:
        if status == ReelStatus.CONSUMED:
            # Join to the consumed movement to filter by its timestamp
            query = query.join(
                ReelMovement,
                (ReelMovement.reel_id == Reel.id) & (ReelMovement.movement_type == MovementType.CONSUMED)
            )
            if date_from:
                query = query.filter(ReelMovement.timestamp >= datetime.strptime(date_from, '%Y-%m-%d'))
            if date_to:
                query = query.filter(ReelMovement.timestamp <= datetime.combine(
                    datetime.strptime(date_to, '%Y-%m-%d').date(), datetime.max.time()))
        else:
            if date_from:
                query = query.filter(Reel.date_received >= datetime.strptime(date_from, '%Y-%m-%d').date())
            if date_to:
                query = query.filter(Reel.date_received <= datetime.strptime(date_to, '%Y-%m-%d').date())

    ordered_query = query.join(GSMGrade, Reel.grade_id == GSMGrade.id)\
        .order_by(GSMGrade.gsm_value.asc(), Reel.reel_width.asc(), Reel.date_received.desc())

    # Fetch all filtered reels for chart data, then slice for the current page
    all_filtered = ordered_query.all()
    total_count = len(all_filtered)
    total_pages = max(1, (total_count + per_page - 1) // per_page)
    page = min(page, total_pages)
    start = (page - 1) * per_page
    reels_list = all_filtered[start:start + per_page]

    # Count of consumed reels (for the "show consumed" banner)
    consumed_count = Reel.query.filter_by(status=ReelStatus.CONSUMED).count() if hide_consumed else 0

    # For consumed reels, fetch the consumption date for each reel
    consumed_dates = {}
    if status == ReelStatus.CONSUMED and reels_list:
        reel_ids = [r.id for r in reels_list]
        movements = ReelMovement.query.filter(
            ReelMovement.reel_id.in_(reel_ids),
            ReelMovement.movement_type == MovementType.CONSUMED
        ).all()
        for m in movements:
            consumed_dates[m.reel_id] = m.timestamp

    material_types = MaterialType.query.filter_by(is_active=True).order_by(MaterialType.name).all()
    vendors = Vendor.query.filter_by(is_active=True).order_by(Vendor.name).all()
    grades = GSMGrade.query.filter_by(is_active=True).order_by(GSMGrade.gsm_value).all()
    reel_widths = sorted(set(
        int(r.reel_width) for r in db.session.query(Reel.reel_width).distinct().all()
    ))

    # --- GSM pie chart: reel count per GSM (all inventory reels) ---
    gsm_dist_raw = db.session.query(
        GSMGrade.gsm_value,
        func.count(Reel.id).label('count')
    ).join(Reel, Reel.grade_id == GSMGrade.id).filter(
        Reel.status == ReelStatus.IN_INVENTORY
    ).group_by(GSMGrade.gsm_value).order_by(GSMGrade.gsm_value).all()
    gsm_pie_data = [(int(r.gsm_value), int(r.count)) for r in gsm_dist_raw]

    # --- Top 5 GSM by total weight (in_inventory) ---
    top5_gsm_raw = db.session.query(
        GSMGrade.gsm_value,
        func.count(Reel.id).label('count'),
        func.sum(Reel.current_weight).label('total_weight')
    ).join(Reel, Reel.grade_id == GSMGrade.id).filter(
        Reel.status == ReelStatus.IN_INVENTORY
    ).group_by(GSMGrade.gsm_value).order_by(
        func.sum(Reel.current_weight).desc()
    ).limit(5).all()
    top5_gsm = [(int(r.gsm_value), int(r.count), float(r.total_weight or 0)) for r in top5_gsm_raw]

    # --- Filtered bar chart data (only when filters are active) ---
    has_filters = any([status, vendor_id, material_type_id, grade_id, reel_width_filter, weight_min, weight_max, date_from, date_to, invoice_search, reel_id_search])
    filter_chart_data = None
    if has_filters and all_filtered:
        # Group ALL filtered reels by GSM for the bar chart (not just the current page)
        gsm_groups = {}
        for r in all_filtered:
            gsm_val = int(r.grade.gsm_value)
            if gsm_val not in gsm_groups:
                gsm_groups[gsm_val] = {'count': 0, 'weight': 0}
            gsm_groups[gsm_val]['count'] += 1
            gsm_groups[gsm_val]['weight'] += r.current_weight
        sorted_gsm = sorted(gsm_groups.keys())
        filter_chart_data = {
            'labels': [f'{g} GSM' for g in sorted_gsm],
            'counts': [gsm_groups[g]['count'] for g in sorted_gsm],
            'weights': [round(gsm_groups[g]['weight'], 2) for g in sorted_gsm],
        }

    return render_template('reels.html',
                         reels=reels_list,
                         material_types=material_types,
                         vendors=vendors,
                         grades=grades,
                         reel_widths=reel_widths,
                         consumed_dates=consumed_dates,
                         current_status=status or '',
                         gsm_pie_data=gsm_pie_data,
                         top5_gsm=top5_gsm,
                         has_filters=has_filters,
                         filter_chart_data=filter_chart_data,
                         invoice_search=invoice_search,
                         reel_id_search=reel_id_search,
                         hide_consumed=hide_consumed,
                         consumed_count=consumed_count,
                         total_count=total_count,
                         page=page,
                         per_page=per_page,
                         total_pages=total_pages)


@app.route('/reels/add', methods=['GET', 'POST'])
@role_required('admin', 'manager', 'operator')
def add_reel():
    """Add new reel to inventory"""
    if request.method == 'POST':
        try:
            date_received = datetime.strptime(request.form.get('date_received'), '%Y-%m-%d').date()

            # Vendor: may be a real vendor ID or a pending suggestion prefixed with "p_"
            vendor_raw = request.form.get('vendor_id', '')
            pending_vendor_ref = None
            if vendor_raw.startswith('p_'):
                pending_vendor_ref = int(vendor_raw[2:])
                vendor_id = None
            else:
                vendor_id = int(vendor_raw)

            # Material type: same pending prefix logic
            mt_raw = request.form.get('material_type_id', '')
            pending_mt_ref = None
            if mt_raw.startswith('p_'):
                pending_mt_ref = int(mt_raw[2:])
                material_type_id = None
            else:
                material_type_id = int(mt_raw)

            # Grade: same pending prefix logic
            grade_raw = request.form.get('grade_id', '')
            pending_grade_ref = None
            if grade_raw.startswith('p_'):
                pending_grade_ref = int(grade_raw[2:])
                grade_id = None
            else:
                grade_id = int(grade_raw)

            reel_width = float(request.form.get('reel_width'))
            reel_id_number = request.form.get('reel_id_number', '').strip()
            reel_weight = float(request.form.get('reel_weight'))
            notes = request.form.get('notes', '').strip()
            invoice_number = request.form.get('invoice_number', '').strip()
            inv_date_str = request.form.get('invoice_date', '').strip()
            invoice_date = datetime.strptime(inv_date_str, '%Y-%m-%d').date() if inv_date_str else None

            if not reel_id_number:
                flash('Reel ID Number is required.', 'danger')
                return redirect(url_for('add_reel'))
            if reel_weight <= 0:
                flash('Reel weight must be greater than zero.', 'danger')
                return redirect(url_for('add_reel'))
            if not invoice_number:
                flash('Invoice number is required.', 'danger')
                return redirect(url_for('add_reel'))
            if not inv_date_str:
                flash('Invoice date is required.', 'danger')
                return redirect(url_for('add_reel'))

            # Validate that pending references belong to current user
            if pending_vendor_ref:
                pv = PendingMasterData.query.filter_by(
                    id=pending_vendor_ref, data_type='vendor',
                    submitted_by=session['user_id'], status='pending'
                ).first()
                if not pv:
                    flash('Selected vendor suggestion not found or not owned by you.', 'danger')
                    return redirect(url_for('add_reel'))

            if pending_mt_ref:
                pmt = PendingMasterData.query.filter_by(
                    id=pending_mt_ref, data_type='material_type',
                    submitted_by=session['user_id'], status='pending'
                ).first()
                if not pmt:
                    flash('Selected material type suggestion not found or not owned by you.', 'danger')
                    return redirect(url_for('add_reel'))

            if pending_grade_ref:
                pg = PendingMasterData.query.filter_by(
                    id=pending_grade_ref, data_type='grade',
                    submitted_by=session['user_id'], status='pending'
                ).first()
                if not pg:
                    flash('Selected grade suggestion not found or not owned by you.', 'danger')
                    return redirect(url_for('add_reel'))

            # If still None after pending check, need at least one of vendor/material/grade
            if vendor_id is None and pending_vendor_ref is None:
                flash('Vendor is required.', 'danger')
                return redirect(url_for('add_reel'))
            if material_type_id is None and pending_mt_ref is None:
                flash('Material type is required.', 'danger')
                return redirect(url_for('add_reel'))
            if grade_id is None and pending_grade_ref is None:
                flash('Grade/GSM is required.', 'danger')
                return redirect(url_for('add_reel'))

            # Use a placeholder FK of 1 if pending (reel will be pending_approval anyway)
            # This requires that at least one real vendor/grade/mt exists in master data.
            # Operators always go PENDING_APPROVAL, so admin can reconcile if needed.
            effective_vendor_id = vendor_id or Vendor.query.first().id
            effective_mt_id = material_type_id or MaterialType.query.first().id
            effective_grade_id = grade_id or GSMGrade.query.first().id

            existing = Reel.query.filter_by(reel_id_number=reel_id_number).first()
            if existing:
                flash(f'A reel with ID "{reel_id_number}" already exists.', 'danger')
                return redirect(url_for('add_reel'))

            initial_status = ReelStatus.IN_INVENTORY
            if session.get('role') == 'operator':
                initial_status = ReelStatus.PENDING_APPROVAL

            # Build notes annotation if using pending master data
            pending_note = ''
            if pending_vendor_ref:
                pending_note += f'[Pending vendor: {pv.name}] '
            if pending_mt_ref:
                pending_note += f'[Pending material type: {pmt.name}] '
            if pending_grade_ref:
                pending_note += f'[Pending grade: {pg.name}] '
            full_notes = (pending_note + notes).strip()

            reel = Reel(
                reel_id_number=reel_id_number,
                vendor_id=effective_vendor_id,
                material_type_id=effective_mt_id,
                grade_id=effective_grade_id,
                reel_width=reel_width,
                initial_weight=reel_weight,
                current_weight=reel_weight,
                status=initial_status,
                date_received=date_received,
                received_by=session['user_id'],
                notes=full_notes,
                invoice_number=invoice_number,
                invoice_date=invoice_date
            )
            db.session.add(reel)
            db.session.flush()

            movement = ReelMovement(
                reel_id=reel.id,
                movement_type=MovementType.RECEIVED,
                weight_before=0,
                weight_after=reel_weight,
                weight_used=0,
                performed_by=session['user_id'],
                timestamp=datetime.combine(date_received, datetime.min.time().replace(hour=8)),
                notes='Reel received into inventory'
            )
            db.session.add(movement)

            log_audit('CREATE', 'reel', reel.id,
                     description=f'Added reel {reel_id_number} ({initial_status})')

            db.session.commit()

            if initial_status == ReelStatus.PENDING_APPROVAL:
                flash(f'Reel {reel_id_number} submitted for approval.', 'info')
            else:
                flash(f'Reel {reel_id_number} added to inventory successfully! (Weight: {reel_weight} kg)', 'success')

            return redirect(url_for('add_reel'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error adding reel: {str(e)}', 'danger')

    material_types = MaterialType.query.filter_by(is_active=True).order_by(MaterialType.name).all()
    vendors = Vendor.query.filter_by(is_active=True).order_by(Vendor.name).all()
    grades = GSMGrade.query.filter_by(is_active=True).order_by(GSMGrade.gsm_value).all()

    # Pending suggestions submitted by the current user (so they can use them before approval)
    pending_vendors = PendingMasterData.query.filter_by(
        data_type='vendor', status='pending', submitted_by=session['user_id']
    ).order_by(PendingMasterData.name).all()
    pending_grades = PendingMasterData.query.filter_by(
        data_type='grade', status='pending', submitted_by=session['user_id']
    ).order_by(PendingMasterData.name).all()
    pending_material_types = PendingMasterData.query.filter_by(
        data_type='material_type', status='pending', submitted_by=session['user_id']
    ).order_by(PendingMasterData.name).all()

    # Pending width suggestions from the current user (still usable before approval)
    pending_widths = PendingMasterData.query.filter_by(
        data_type='reel_width', status='pending', submitted_by=session['user_id']
    ).order_by(PendingMasterData.name).all()
    reel_widths_list = [
        int(w.width_mm)
        for w in ReelWidth.query.filter_by(is_active=True).order_by(ReelWidth.width_mm).all()
    ]

    return render_template('add_reel.html',
                         material_types=material_types,
                         vendors=vendors,
                         grades=grades,
                         reel_widths=reel_widths_list,
                         today=_utcnow().date(),
                         pending_vendors=pending_vendors,
                         pending_grades=pending_grades,
                         pending_material_types=pending_material_types,
                         pending_widths=pending_widths)


@app.route('/reels/edit/<int:reel_id>', methods=['GET', 'POST'])
@role_required('admin', 'manager', 'operator')
def edit_reel(reel_id):
    """Edit reel metadata. Operators may edit once while pending; admins/managers always can."""
    reel = Reel.query.get_or_404(reel_id)
    user_role = session.get('role')
    user_id = session.get('user_id')

    allowed_statuses = [ReelStatus.IN_INVENTORY, ReelStatus.PENDING_APPROVAL,
                        ReelStatus.NEEDS_REVISION, ReelStatus.REJECTED]
    if reel.status not in allowed_statuses:
        flash('Cannot edit a reel in its current state.', 'danger')
        return redirect(url_for('reels'))

    if not reel.can_edit(user_id, user_role):
        if user_role == 'operator':
            flash('You can only edit your own pending reels once. Contact a manager if changes are needed.', 'warning')
        else:
            flash('You do not have permission to edit this reel.', 'danger')
        return redirect(url_for('reels'))

    if request.method == 'POST':
        edit_reason = request.form.get('edit_reason', '').strip()
        if not edit_reason:
            flash('A reason for editing is required.', 'danger')
            return redirect(url_for('edit_reel', reel_id=reel_id))

        try:
            old_values = {
                'reel_id_number': reel.reel_id_number,
                'vendor': reel.vendor.name,
                'material_type': reel.material_type.name,
                'grade': reel.grade.gsm_value,
                'reel_width': reel.reel_width,
                'weight': reel.initial_weight,
                'invoice_number': reel.invoice_number,
                'invoice_date': str(reel.invoice_date) if reel.invoice_date else None
            }

            reel.vendor_id = int(request.form.get('vendor_id'))
            reel.material_type_id = int(request.form.get('material_type_id'))
            reel.grade_id = int(request.form.get('grade_id'))
            reel.reel_width = float(request.form.get('reel_width'))
            reel.notes = request.form.get('notes', '').strip()
            reel.invoice_number = request.form.get('invoice_number', '').strip() or None
            inv_date = request.form.get('invoice_date', '').strip()
            reel.invoice_date = datetime.strptime(inv_date, '%Y-%m-%d').date() if inv_date else None

            new_weight = float(request.form.get('reel_weight'))
            if new_weight <= 0:
                flash('Reel weight must be greater than zero.', 'danger')
                return redirect(url_for('edit_reel', reel_id=reel_id))

            if new_weight != reel.initial_weight:
                weight_diff = new_weight - reel.initial_weight
                reel.initial_weight = new_weight
                reel.current_weight = max(0, reel.current_weight + weight_diff)

            # Operator edit handling
            if user_role == 'operator':
                reel.operator_edit_count += 1
                if reel.status in (ReelStatus.NEEDS_REVISION, ReelStatus.REJECTED):
                    reel.status = ReelStatus.PENDING_APPROVAL
                    reel.rejection_reason = None

            new_values = {
                'reel_id_number': reel.reel_id_number,
                'vendor': reel.vendor.name,
                'material_type': reel.material_type.name,
                'grade': reel.grade.gsm_value,
                'reel_width': reel.reel_width,
                'weight': reel.initial_weight,
                'invoice_number': reel.invoice_number,
                'invoice_date': str(reel.invoice_date) if reel.invoice_date else None
            }

            log_audit('UPDATE', 'reel', reel.id,
                     old_value=old_values,
                     new_value=new_values,
                     description=f'Updated reel {reel.reel_id_number}. Reason: {edit_reason}')

            db.session.commit()
            flash(f'Reel {reel.reel_id_number} updated successfully!', 'success')
            return redirect(url_for('reels'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error updating reel: {str(e)}', 'danger')

    material_types = MaterialType.query.filter_by(is_active=True).order_by(MaterialType.name).all()
    vendors = Vendor.query.filter_by(is_active=True).order_by(Vendor.name).all()
    grades = GSMGrade.query.filter_by(is_active=True).order_by(GSMGrade.gsm_value).all()

    operator_edit_locked = (
        user_role == 'operator' and
        reel.status == ReelStatus.PENDING_APPROVAL and
        reel.operator_edit_count > 0
    )

    reel_widths_list = [
        int(w.width_mm)
        for w in ReelWidth.query.filter_by(is_active=True).order_by(ReelWidth.width_mm).all()
    ]
    # Ensure the reel's current width is always selectable even if deactivated
    if reel.reel_width and int(reel.reel_width) not in reel_widths_list:
        reel_widths_list = sorted(reel_widths_list + [int(reel.reel_width)])


    return render_template('edit_reel.html',
                         reel=reel,
                         material_types=material_types,
                         vendors=vendors,
                         grades=grades,
                         reel_widths=reel_widths_list,
                         operator_edit_locked=operator_edit_locked)


@app.route('/reels/rejected')
@role_required('operator')
def rejected_reels():
    """Show the current operator's rejected reels so they can review and resubmit."""
    reels = Reel.query.filter_by(
        received_by=session['user_id'],
        status=ReelStatus.REJECTED
    ).order_by(Reel.updated_at.desc()).all()
    return render_template('rejected_reels.html', reels=reels)


@app.route('/reels/delete/<int:reel_id>', methods=['POST'])
@role_required('admin', 'manager')
def delete_reel(reel_id):
    """Delete a reel (only if in_inventory with no production history)"""
    reel = Reel.query.get_or_404(reel_id)

    if reel.status != ReelStatus.IN_INVENTORY:
        flash('Cannot delete a reel that is not in inventory.', 'danger')
        return redirect(url_for('reels'))

    # Check if reel has production movements
    production_movements = ReelMovement.query.filter(
        ReelMovement.reel_id == reel_id,
        ReelMovement.movement_type != MovementType.RECEIVED
    ).count()

    if production_movements > 0:
        flash('Cannot delete a reel that has production history.', 'danger')
        return redirect(url_for('reels'))

    try:
        log_audit('DELETE', 'reel', reel.id,
                 old_value={'reel_id_number': reel.reel_id_number, 'weight': reel.initial_weight},
                 description=f'Deleted reel {reel.reel_id_number}')

        ReelMovement.query.filter_by(reel_id=reel_id).delete()
        db.session.delete(reel)
        db.session.commit()
        flash(f'Reel {reel.reel_id_number} deleted successfully!', 'success')

    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting reel: {str(e)}', 'danger')

    return redirect(url_for('reels'))


@app.route('/reels/<int:reel_id>')
@login_required
def reel_detail(reel_id):
    """View full reel details and movement history"""
    reel = Reel.query.get_or_404(reel_id)
    movements = ReelMovement.query.filter_by(reel_id=reel_id)\
        .order_by(ReelMovement.timestamp.desc()).all()

    return render_template('reel_detail.html', reel=reel, movements=movements)


# ============================================================================
# PRODUCTION WORKFLOW ROUTES
# ============================================================================

@app.route('/production/send', methods=['GET', 'POST'])
@role_required('admin', 'manager', 'operator')
def send_to_production():
    """Send a reel from inventory to a production line"""
    if request.method == 'POST':
        try:
            reel_ids = [int(x) for x in request.form.getlist('reel_ids') if x]
            notes = request.form.get('notes', '').strip()
            machine_id_raw = request.form.get('machine_id', '').strip()
            machine_id = int(machine_id_raw) if machine_id_raw else None

            production_date_raw = request.form.get('production_date', '').strip()
            if production_date_raw:
                movement_timestamp = datetime.combine(
                    datetime.strptime(production_date_raw, '%Y-%m-%d').date(),
                    datetime.min.time().replace(hour=8)
                )
            else:
                movement_timestamp = _utcnow()

            if not reel_ids:
                flash('Please select at least one reel.', 'danger')
                return redirect(url_for('send_to_production'))

            is_operator = session.get('role') == 'operator'
            processed = []

            for reel_id in reel_ids:
                reel = Reel.query.get(reel_id)
                if not reel or reel.status != ReelStatus.IN_INVENTORY:
                    flash(f'Reel {reel_id} is not available in inventory — skipped.', 'warning')
                    continue

                if is_operator:
                    reel.status = 'pending_production'
                    movement_type = 'pending_send_production'
                    audit_desc = f'Operator requested to send reel {reel.reel_id_number} to production (pending approval)'
                else:
                    reel.status = ReelStatus.IN_PRODUCTION
                    movement_type = MovementType.SENT_TO_PRODUCTION
                    audit_desc = f'Sent reel {reel.reel_id_number} to production'

                reel.current_machine_id = machine_id

                movement = ReelMovement(
                    reel_id=reel.id,
                    movement_type=movement_type,
                    weight_before=reel.current_weight,
                    weight_after=reel.current_weight,
                    weight_used=0,
                    machine_id=machine_id,
                    performed_by=session['user_id'],
                    timestamp=movement_timestamp,
                    notes=notes or 'Sent to production'
                )
                db.session.add(movement)
                log_audit('UPDATE', 'reel', reel.id, description=audit_desc)
                processed.append(reel.reel_id_number)

            db.session.commit()

            if processed:
                reel_list_str = ', '.join(processed)
                if is_operator:
                    flash(f'{len(processed)} reel(s) submitted for production approval: {reel_list_str}.', 'success')
                else:
                    flash(f'{len(processed)} reel(s) sent to production: {reel_list_str}.', 'success')

            return redirect(url_for('send_to_production') if is_operator else url_for('reels'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error sending reel to production: {str(e)}', 'danger')

    # GET: show form with filter data
    available_reels = Reel.query.filter_by(status=ReelStatus.IN_INVENTORY)\
        .order_by(Reel.reel_id_number).all()
    vendors = Vendor.query.filter_by(is_active=True).order_by(Vendor.name).all()
    material_types = MaterialType.query.filter_by(is_active=True).order_by(MaterialType.name).all()
    grades = GSMGrade.query.filter_by(is_active=True).order_by(GSMGrade.gsm_value).all()
    reel_widths = sorted(set(int(r.reel_width) for r in available_reels))

    return render_template('send_to_production.html',
                         available_reels=available_reels,
                         vendors=vendors,
                         material_types=material_types,
                         grades=grades,
                         reel_widths=reel_widths,
                         today=_utcnow().date())


@app.route('/production/return', methods=['GET', 'POST'])
@role_required('admin', 'manager', 'operator')
def return_from_production():
    """Return a reel from production with weight used"""
    if request.method == 'POST':
        try:
            reel_ids = [int(x) for x in request.form.getlist('reel_ids') if x]
            notes = request.form.get('notes', '').strip()

            return_date_raw = request.form.get('return_date', '').strip()
            if return_date_raw:
                movement_timestamp = datetime.combine(
                    datetime.strptime(return_date_raw, '%Y-%m-%d').date(),
                    datetime.min.time().replace(hour=8)
                )
            else:
                movement_timestamp = _utcnow()

            if not reel_ids:
                flash('Please select at least one reel.', 'danger')
                return redirect(url_for('return_from_production'))

            is_operator = session.get('role') == 'operator'
            processed = []

            for reel_id in reel_ids:
                reel = Reel.query.get(reel_id)
                if not reel or reel.status != ReelStatus.IN_PRODUCTION:
                    flash(f'Reel {reel_id} is not in production — skipped.', 'warning')
                    continue

                weight_used_raw = request.form.get(f'weight_used_{reel_id}', '').strip()
                if not weight_used_raw:
                    flash(f'No weight entered for reel {reel.reel_id_number} — skipped.', 'warning')
                    continue

                weight_used = float(weight_used_raw)

                if weight_used < 0:
                    flash(f'Weight used cannot be negative for reel {reel.reel_id_number} — skipped.', 'warning')
                    continue

                if weight_used > reel.current_weight:
                    flash(f'Weight used ({round(weight_used)} kg) exceeds current weight for reel {reel.reel_id_number} — skipped.', 'warning')
                    continue

                if is_operator:
                    reel.status = ReelStatus.PENDING_RETURN
                    movement = ReelMovement(
                        reel_id=reel.id,
                        movement_type=MovementType.PENDING_RETURN_PRODUCTION,
                        weight_before=reel.current_weight,
                        weight_after=max(0.0, reel.current_weight - weight_used),
                        weight_used=weight_used,
                        machine_id=None,
                        performed_by=session['user_id'],
                        timestamp=movement_timestamp,
                        notes=notes or 'Return from production (pending approval)'
                    )
                    db.session.add(movement)
                    log_audit('UPDATE', 'reel', reel.id,
                             description=f'Operator requested return of reel {reel.reel_id_number} from production. Weight used: {round(weight_used)} kg (pending approval)')
                    processed.append(f'{reel.reel_id_number} (pending)')
                else:
                    weight_before = reel.current_weight
                    remaining = reel.current_weight - weight_used

                    if remaining <= 0:
                        reel.current_weight = 0
                        reel.status = ReelStatus.CONSUMED
                        movement_type = MovementType.CONSUMED
                    else:
                        reel.current_weight = remaining
                        reel.status = ReelStatus.IN_INVENTORY
                        movement_type = MovementType.RETURNED_FROM_PRODUCTION

                    reel.current_machine_id = None

                    movement = ReelMovement(
                        reel_id=reel.id,
                        movement_type=movement_type,
                        weight_before=weight_before,
                        weight_after=reel.current_weight,
                        weight_used=weight_used,
                        machine_id=None,
                        performed_by=session['user_id'],
                        timestamp=movement_timestamp,
                        notes=notes or 'Returned from production'
                    )
                    db.session.add(movement)
                    log_audit('UPDATE', 'reel', reel.id,
                             description=f'Reel {reel.reel_id_number} returned from production. Used: {round(weight_used)} kg, Remaining: {round(reel.current_weight)} kg')
                    processed.append(reel.reel_id_number)

            db.session.commit()

            if processed:
                if is_operator:
                    flash(f'{len(processed)} return(s) submitted for approval: {", ".join(processed)}.', 'success')
                else:
                    flash(f'{len(processed)} reel(s) returned from production: {", ".join(processed)}.', 'success')

            return redirect(url_for('return_from_production') if is_operator else url_for('reels'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error returning reel from production: {str(e)}', 'danger')

    # GET: show form with filter data
    production_reels = Reel.query.filter_by(status=ReelStatus.IN_PRODUCTION)\
        .order_by(Reel.reel_id_number).all()
    vendors = Vendor.query.filter_by(is_active=True).order_by(Vendor.name).all()
    material_types = MaterialType.query.filter_by(is_active=True).order_by(MaterialType.name).all()
    grades = GSMGrade.query.filter_by(is_active=True).order_by(GSMGrade.gsm_value).all()
    reel_widths = sorted(set(int(r.reel_width) for r in production_reels))

    return render_template('return_from_production.html',
                         production_reels=production_reels,
                         vendors=vendors,
                         material_types=material_types,
                         grades=grades,
                         reel_widths=reel_widths,
                         today=_utcnow().date())


@app.route('/api/reels/search')
@login_required
def api_search_reels():
    """AJAX endpoint for searching reels"""
    q = request.args.get('q', '').strip()
    status = request.args.get('status', '')

    query = Reel.query

    if status:
        query = query.filter(Reel.status == status)
    if q:
        query = query.filter(Reel.reel_id_number.contains(q))

    reels_list = query.order_by(Reel.reel_id_number).limit(50).all()

    return jsonify([{
        'id': r.id,
        'reel_id_number': r.reel_id_number,
        'vendor': r.vendor.name,
        'material_type': r.material_type.name,
        'gsm': int(r.grade.gsm_value) if r.grade.gsm_value else 0,
        'reel_width': r.reel_width,
        'current_weight': r.current_weight,
        'status': r.status,
        'machine': r.current_machine.name if r.current_machine else None
    } for r in reels_list])


# ============================================================================
# MATERIAL TYPES MANAGEMENT
# ============================================================================

@app.route('/material_types')
@login_required
def material_types():
    """View all material types"""
    material_types_list = MaterialType.query.order_by(MaterialType.name).all()
    return render_template('material_types.html', material_types=material_types_list)


@app.route('/material_types/add', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def add_material_type():
    """Add new material type"""
    if request.method == 'POST':
        try:
            name = (request.form.get('name') or '').strip()
            description = request.form.get('description', '').strip()

            # Check for duplicates
            existing = MaterialType.query.filter_by(name=name).first()
            if existing:
                flash('Material type with this name already exists.', 'danger')
                return redirect(url_for('add_material_type'))

            material_type = MaterialType(
                name=name,
                description=description
            )

            db.session.add(material_type)
            db.session.flush()

            # Log audit
            log_audit('CREATE', 'material_type', material_type.id,
                     description=f'Added material type: {name}')

            db.session.commit()
            flash('Material type added successfully!', 'success')
            return redirect(url_for('material_types'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error adding material type: {str(e)}', 'danger')

    return render_template('add_material_type.html')


@app.route('/material_types/edit/<int:material_type_id>', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def edit_material_type(material_type_id):
    """Edit material type"""
    material_type = MaterialType.query.get_or_404(material_type_id)

    if request.method == 'POST':
        try:
            old_values = {
                'name': material_type.name
            }

            name = (request.form.get('name') or '').strip()

            # Check for duplicates (excluding current material type)
            existing = MaterialType.query.filter(MaterialType.name == name, MaterialType.id != material_type_id).first()
            if existing:
                flash('Material type with this name already exists.', 'danger')
                return redirect(url_for('edit_material_type', material_type_id=material_type_id))

            material_type.name = name
            material_type.description = request.form.get('description', '').strip()
            material_type.is_active = request.form.get('is_active') == 'on'

            new_values = {
                'name': material_type.name
            }

            # Log audit
            log_audit('UPDATE', 'material_type', material_type.id,
                     old_value=old_values,
                     new_value=new_values,
                     description=f'Updated material type #{material_type_id}')

            db.session.commit()
            flash('Material type updated successfully!', 'success')
            return redirect(url_for('material_types'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error updating material type: {str(e)}', 'danger')

    return render_template('edit_material_type.html', material_type=material_type)


@app.route('/material_types/toggle/<int:material_type_id>', methods=['POST'])
@role_required('admin')
def toggle_material_type(material_type_id):
    """Toggle material type active/inactive status. Admin only."""
    material_type = MaterialType.query.get_or_404(material_type_id)
    try:
        material_type.is_active = not material_type.is_active
        action = 'Activated' if material_type.is_active else 'Deactivated'
        log_audit('UPDATE', 'material_type', material_type.id,
                  description=f'{action} material type: {material_type.name}')
        db.session.commit()
        flash(f'Material type "{material_type.name}" {action.lower()} successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating material type: {str(e)}', 'danger')
    return redirect(url_for('material_types'))


@app.route('/material_types/delete/<int:material_type_id>', methods=['POST'])
@role_required('admin')
def delete_material_type(material_type_id):
    """Delete a material type. Blocked if it has reels associated. Admin only."""
    material_type = MaterialType.query.get_or_404(material_type_id)
    if Reel.query.filter_by(material_type_id=material_type.id).first():
        flash(
            f'Cannot delete "{material_type.name}" — it has reels associated with it. '
            'Deactivate it instead.',
            'danger'
        )
        return redirect(url_for('material_types'))
    try:
        name = material_type.name
        log_audit('DELETE', 'material_type', material_type.id,
                  description=f'Deleted material type: {name}')
        db.session.delete(material_type)
        db.session.commit()
        flash(f'Material type "{name}" deleted successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting material type: {str(e)}', 'danger')
    return redirect(url_for('material_types'))


# ============================================================================
# VENDORS MANAGEMENT
# ============================================================================

@app.route('/vendors')
@login_required
def vendors():
    """View all vendors"""
    vendors_list = Vendor.query.order_by(Vendor.name).all()
    return render_template('vendors.html', vendors=vendors_list)


@app.route('/vendors/add', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def add_vendor():
    """Add new vendor"""
    if request.method == 'POST':
        try:
            name = (request.form.get('name') or '').strip()
            description = request.form.get('description', '').strip()

            # Check for duplicates
            existing = Vendor.query.filter_by(name=name).first()
            if existing:
                flash('Vendor with this name already exists.', 'danger')
                return redirect(url_for('add_vendor'))

            vendor = Vendor(
                name=name,
                description=description
            )

            db.session.add(vendor)
            db.session.flush()

            # Log audit
            log_audit('CREATE', 'vendor', vendor.id,
                     description=f'Added vendor: {name}')

            db.session.commit()
            flash('Vendor added successfully!', 'success')
            return redirect(url_for('vendors'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error adding vendor: {str(e)}', 'danger')

    return render_template('add_vendor.html')


@app.route('/vendors/edit/<int:vendor_id>', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def edit_vendor(vendor_id):
    """Edit vendor"""
    vendor = Vendor.query.get_or_404(vendor_id)

    if request.method == 'POST':
        try:
            old_values = {
                'name': vendor.name
            }

            name = (request.form.get('name') or '').strip()

            # Check for duplicates (excluding current vendor)
            existing = Vendor.query.filter(Vendor.name == name, Vendor.id != vendor_id).first()
            if existing:
                flash('Vendor with this name already exists.', 'danger')
                return redirect(url_for('edit_vendor', vendor_id=vendor_id))

            vendor.name = name
            vendor.description = request.form.get('description', '').strip()
            vendor.is_active = request.form.get('is_active') == 'on'

            new_values = {
                'name': vendor.name
            }

            # Log audit
            log_audit('UPDATE', 'vendor', vendor.id,
                     old_value=old_values,
                     new_value=new_values,
                     description=f'Updated vendor #{vendor_id}')

            db.session.commit()
            flash('Vendor updated successfully!', 'success')
            return redirect(url_for('vendors'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error updating vendor: {str(e)}', 'danger')

    return render_template('edit_vendor.html', vendor=vendor)


@app.route('/vendors/toggle/<int:vendor_id>', methods=['POST'])
@role_required('admin')
def toggle_vendor(vendor_id):
    """Toggle vendor active/inactive status. Admin only."""
    vendor = Vendor.query.get_or_404(vendor_id)
    try:
        vendor.is_active = not vendor.is_active
        action = 'Activated' if vendor.is_active else 'Deactivated'
        log_audit('UPDATE', 'vendor', vendor.id,
                  description=f'{action} vendor: {vendor.name}')
        db.session.commit()
        flash(f'Vendor "{vendor.name}" {action.lower()} successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating vendor: {str(e)}', 'danger')
    return redirect(url_for('vendors'))


@app.route('/vendors/delete/<int:vendor_id>', methods=['POST'])
@role_required('admin')
def delete_vendor(vendor_id):
    """Delete a vendor. Blocked if the vendor has any reels. Admin only."""
    vendor = Vendor.query.get_or_404(vendor_id)
    if Reel.query.filter_by(vendor_id=vendor.id).first():
        flash(
            f'Cannot delete "{vendor.name}" — it has reels associated with it. '
            'Deactivate it instead.',
            'danger'
        )
        return redirect(url_for('vendors'))
    try:
        vendor_name = vendor.name
        log_audit('DELETE', 'vendor', vendor.id,
                  description=f'Deleted vendor: {vendor_name}')
        db.session.delete(vendor)
        db.session.commit()
        flash(f'Vendor "{vendor_name}" deleted successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting vendor: {str(e)}', 'danger')
    return redirect(url_for('vendors'))


# ============================================================================
# MACHINES MANAGEMENT
# ============================================================================

@app.route('/machines')
@login_required
def machines():
    """View all machines"""
    machines_list = Machine.query.order_by(Machine.name).all()
    return render_template('machines.html', machines=machines_list)


@app.route('/machines/add', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def add_machine():
    """Add new machine"""
    if request.method == 'POST':
        try:
            name = (request.form.get('name') or '').strip()
            line_number = request.form.get('line_number', '').strip()
            capacity = request.form.get('capacity')
            description = request.form.get('description', '').strip()

            # Check for duplicates
            existing = Machine.query.filter_by(name=name).first()
            if existing:
                flash('Machine with this name already exists.', 'danger')
                return redirect(url_for('add_machine'))

            machine = Machine(
                name=name,
                line_number=line_number,
                capacity=float(capacity) if capacity else None,
                description=description
            )

            db.session.add(machine)
            db.session.flush()

            # Log audit
            log_audit('CREATE', 'machine', machine.id,
                     description=f'Added machine: {name}')

            db.session.commit()
            flash('Machine added successfully!', 'success')
            return redirect(url_for('machines'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error adding machine: {str(e)}', 'danger')

    return render_template('add_machine.html')


@app.route('/machines/edit/<int:machine_id>', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def edit_machine(machine_id):
    """Edit machine"""
    machine = Machine.query.get_or_404(machine_id)

    if request.method == 'POST':
        try:
            old_values = {
                'name': machine.name,
                'line_number': machine.line_number
            }

            name = (request.form.get('name') or '').strip()

            # Check for duplicates (excluding current machine)
            existing = Machine.query.filter(Machine.name == name, Machine.id != machine_id).first()
            if existing:
                flash('Machine with this name already exists.', 'danger')
                return redirect(url_for('edit_machine', machine_id=machine_id))

            machine.name = name
            machine.line_number = request.form.get('line_number', '').strip()
            capacity = request.form.get('capacity')
            machine.capacity = float(capacity) if capacity else None
            machine.description = request.form.get('description', '').strip()
            machine.is_active = request.form.get('is_active') == 'on'

            new_values = {
                'name': machine.name,
                'line_number': machine.line_number
            }

            # Log audit
            log_audit('UPDATE', 'machine', machine.id,
                     old_value=old_values,
                     new_value=new_values,
                     description=f'Updated machine #{machine_id}')

            db.session.commit()
            flash('Machine updated successfully!', 'success')
            return redirect(url_for('machines'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error updating machine: {str(e)}', 'danger')

    return render_template('edit_machine.html', machine=machine)


# ============================================================================
# GSM/GRADES MANAGEMENT
# ============================================================================

@app.route('/grades')
@login_required
def grades():
    """View all grades"""
    grades_list = GSMGrade.query.order_by(GSMGrade.name).all()
    return render_template('grades.html', grades=grades_list)


@app.route('/grades/add', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def add_grade():
    """Add new grade"""
    if request.method == 'POST':
        try:
            name = (request.form.get('name') or '').strip()
            gsm_value = request.form.get('gsm_value')
            description = request.form.get('description', '').strip()

            # Check for duplicates
            existing = GSMGrade.query.filter_by(name=name).first()
            if existing:
                flash('Grade with this name already exists.', 'danger')
                return redirect(url_for('add_grade'))

            grade = GSMGrade(
                name=name,
                gsm_value=float(gsm_value) if gsm_value else None,
                description=description
            )

            db.session.add(grade)
            db.session.flush()

            # Log audit
            log_audit('CREATE', 'gsm_grade', grade.id,
                     description=f'Added grade: {name}')

            db.session.commit()
            flash('Grade added successfully!', 'success')
            return redirect(url_for('grades'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error adding grade: {str(e)}', 'danger')

    return render_template('add_grade.html')


@app.route('/grades/edit/<int:grade_id>', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def edit_grade(grade_id):
    """Edit grade"""
    grade = GSMGrade.query.get_or_404(grade_id)

    if request.method == 'POST':
        try:
            old_values = {
                'name': grade.name,
                'gsm_value': grade.gsm_value
            }

            name = (request.form.get('name') or '').strip()

            # Check for duplicates (excluding current grade)
            existing = GSMGrade.query.filter(GSMGrade.name == name, GSMGrade.id != grade_id).first()
            if existing:
                flash('Grade with this name already exists.', 'danger')
                return redirect(url_for('edit_grade', grade_id=grade_id))

            grade.name = name
            gsm_value = request.form.get('gsm_value')
            grade.gsm_value = float(gsm_value) if gsm_value else None
            grade.description = request.form.get('description', '').strip()
            grade.is_active = request.form.get('is_active') == 'on'

            new_values = {
                'name': grade.name,
                'gsm_value': grade.gsm_value
            }

            # Log audit
            log_audit('UPDATE', 'gsm_grade', grade.id,
                     old_value=old_values,
                     new_value=new_values,
                     description=f'Updated grade #{grade_id}')

            db.session.commit()
            flash('Grade updated successfully!', 'success')
            return redirect(url_for('grades'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error updating grade: {str(e)}', 'danger')

    return render_template('edit_grade.html', grade=grade)


@app.route('/grades/toggle/<int:grade_id>', methods=['POST'])
@role_required('admin')
def toggle_grade(grade_id):
    """Toggle grade active/inactive status. Admin only."""
    grade = GSMGrade.query.get_or_404(grade_id)
    try:
        grade.is_active = not grade.is_active
        action = 'Activated' if grade.is_active else 'Deactivated'
        log_audit('UPDATE', 'gsm_grade', grade.id,
                  description=f'{action} grade: {grade.name}')
        db.session.commit()
        flash(f'Grade "{grade.name}" {action.lower()} successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating grade: {str(e)}', 'danger')
    return redirect(url_for('grades'))


@app.route('/grades/delete/<int:grade_id>', methods=['POST'])
@role_required('admin')
def delete_grade(grade_id):
    """Delete a grade. Blocked if any reels reference it. Admin only."""
    grade = GSMGrade.query.get_or_404(grade_id)
    if Reel.query.filter_by(grade_id=grade.id).first():
        flash(
            f'Cannot delete "{grade.name}" — it has reels associated with it. '
            'Deactivate it instead.',
            'danger'
        )
        return redirect(url_for('grades'))
    try:
        name = grade.name
        log_audit('DELETE', 'gsm_grade', grade.id,
                  description=f'Deleted grade: {name}')
        db.session.delete(grade)
        db.session.commit()
        flash(f'Grade "{name}" deleted successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting grade: {str(e)}', 'danger')
    return redirect(url_for('grades'))


# ============================================================================
# REEL WIDTHS MANAGEMENT
# ============================================================================

@app.route('/reel-widths')
@login_required
def reel_widths():
    """View all reel width master data."""
    widths = ReelWidth.query.order_by(ReelWidth.width_mm).all()
    return render_template('reel_widths.html', widths=widths)


@app.route('/reel-widths/add', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def add_reel_width():
    """Add a new reel width. Admin and Manager only."""
    if request.method == 'POST':
        try:
            raw = (request.form.get('width_mm') or '').strip()
            if not raw:
                flash('Width value is required.', 'danger')
                return redirect(url_for('add_reel_width'))
            width_mm = float(raw)
            if width_mm <= 0:
                flash('Width must be a positive number.', 'danger')
                return redirect(url_for('add_reel_width'))

            existing = ReelWidth.query.filter_by(width_mm=width_mm).first()
            if existing:
                flash(f'{int(width_mm)} mm already exists in the master list.', 'danger')
                return redirect(url_for('add_reel_width'))

            rw = ReelWidth(width_mm=width_mm)
            db.session.add(rw)
            db.session.flush()
            log_audit('CREATE', 'reel_width', rw.id,
                      description=f'Added reel width: {int(width_mm)} mm')
            db.session.commit()
            flash(f'Reel width {int(width_mm)} mm added successfully.', 'success')
            return redirect(url_for('reel_widths'))
        except ValueError:
            flash('Width must be a valid number.', 'danger')
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding reel width: {str(e)}', 'danger')
    return render_template('add_reel_width.html')


@app.route('/reel-widths/edit/<int:width_id>', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def edit_reel_width(width_id):
    """Edit a reel width. Admin and Manager only."""
    rw = ReelWidth.query.get_or_404(width_id)

    if request.method == 'POST':
        try:
            raw = (request.form.get('width_mm') or '').strip()
            if not raw:
                flash('Width value is required.', 'danger')
                return redirect(url_for('edit_reel_width', width_id=width_id))
            width_mm = float(raw)
            if width_mm <= 0:
                flash('Width must be a positive number.', 'danger')
                return redirect(url_for('edit_reel_width', width_id=width_id))

            existing = ReelWidth.query.filter(
                ReelWidth.width_mm == width_mm, ReelWidth.id != width_id
            ).first()
            if existing:
                flash(f'{int(width_mm)} mm already exists in the master list.', 'danger')
                return redirect(url_for('edit_reel_width', width_id=width_id))

            old_mm = rw.width_mm
            rw.width_mm = width_mm
            rw.is_active = request.form.get('is_active') == 'on'
            log_audit('UPDATE', 'reel_width', rw.id,
                      old_value={'width_mm': old_mm},
                      new_value={'width_mm': width_mm},
                      description=f'Updated reel width #{width_id}')
            db.session.commit()
            flash(f'Reel width updated to {int(width_mm)} mm.', 'success')
            return redirect(url_for('reel_widths'))
        except ValueError:
            flash('Width must be a valid number.', 'danger')
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating reel width: {str(e)}', 'danger')

    return render_template('edit_reel_width.html', rw=rw)


@app.route('/reel-widths/toggle/<int:width_id>', methods=['POST'])
@role_required('admin')
def toggle_reel_width(width_id):
    """Toggle reel width active/inactive. Admin only."""
    rw = ReelWidth.query.get_or_404(width_id)
    try:
        rw.is_active = not rw.is_active
        action = 'Activated' if rw.is_active else 'Deactivated'
        log_audit('UPDATE', 'reel_width', rw.id,
                  description=f'{action} reel width: {int(rw.width_mm)} mm')
        db.session.commit()
        flash(f'Reel width {int(rw.width_mm)} mm {action.lower()} successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating reel width: {str(e)}', 'danger')
    return redirect(url_for('reel_widths'))


@app.route('/reel-widths/delete/<int:width_id>', methods=['POST'])
@role_required('admin')
def delete_reel_width(width_id):
    """Delete a reel width. Blocked if any reels use it. Admin only."""
    rw = ReelWidth.query.get_or_404(width_id)
    if Reel.query.filter_by(reel_width=rw.width_mm).first():
        flash(
            f'Cannot delete {int(rw.width_mm)} mm — reels exist with this width. '
            'Deactivate it instead.',
            'danger'
        )
        return redirect(url_for('reel_widths'))
    try:
        mm = int(rw.width_mm)
        log_audit('DELETE', 'reel_width', rw.id,
                  description=f'Deleted reel width: {mm} mm')
        db.session.delete(rw)
        db.session.commit()
        flash(f'Reel width {mm} mm deleted successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting reel width: {str(e)}', 'danger')
    return redirect(url_for('reel_widths'))


# ============================================================================
# USER MANAGEMENT (Admin Only)
# ============================================================================

@app.route('/users')
@role_required('admin')
def users():
    """View all users, split into Active / Inactive tabs (Admin only)"""
    active_users = User.query.filter_by(is_active=True).order_by(User.username).all()
    inactive_users = User.query.filter_by(is_active=False).order_by(User.username).all()
    return render_template('users.html', active_users=active_users, inactive_users=inactive_users)


@app.route('/users/add', methods=['GET', 'POST'])
@role_required('admin')
def add_user():
    """Add new user (Admin only)"""
    if request.method == 'POST':
        try:
            username = (request.form.get('username') or '').strip()
            password = (request.form.get('password') or '').strip()
            full_name = (request.form.get('full_name') or '').strip()
            role = request.form.get('role')
            email = request.form.get('email', '').strip()

            # Validate required fields
            if not username:
                flash('Username is required.', 'danger')
                return redirect(url_for('add_user'))
            if not password or len(password) < 6:
                flash('Password must be at least 6 characters.', 'danger')
                return redirect(url_for('add_user'))
            if not full_name:
                flash('Full name is required.', 'danger')
                return redirect(url_for('add_user'))

            # Check for duplicates
            existing = User.query.filter_by(username=username).first()
            if existing:
                flash('Username already exists.', 'danger')
                return redirect(url_for('add_user'))

            user = User(
                username=username,
                full_name=full_name,
                role=role,
                email=email
            )
            user.set_password(password)

            db.session.add(user)
            db.session.flush()

            # Log audit
            log_audit('CREATE', 'users', user.id,
                     description=f'Added user: {username} ({role})')

            db.session.commit()
            flash('User added successfully!', 'success')
            return redirect(url_for('users'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error adding user: {str(e)}', 'danger')

    return render_template('add_user.html')


@app.route('/users/edit/<int:user_id>', methods=['GET', 'POST'])
@role_required('admin')
def edit_user(user_id):
    """Edit user (Admin only)"""
    user = User.query.get_or_404(user_id)

    if request.method == 'POST':
        try:
            old_values = {
                'username': user.username,
                'role': user.role
            }

            username = (request.form.get('username') or '').strip()

            # Check for duplicates (excluding current user)
            existing = User.query.filter(User.username == username, User.id != user_id).first()
            if existing:
                flash('Username already exists.', 'danger')
                return redirect(url_for('edit_user', user_id=user_id))

            user.username = username
            user.full_name = (request.form.get('full_name') or '').strip()
            user.role = request.form.get('role')
            user.email = request.form.get('email', '').strip()
            user.is_active = request.form.get('is_active') == 'on'

            # Update password if provided
            new_password = request.form.get('password')
            if new_password:
                user.set_password(new_password)

            new_values = {
                'username': user.username,
                'role': user.role
            }

            # Log audit
            log_audit('UPDATE', 'users', user.id,
                     old_value=old_values,
                     new_value=new_values,
                     description=f'Updated user #{user_id}')

            db.session.commit()
            flash('User updated successfully!', 'success')
            return redirect(url_for('users'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error updating user: {str(e)}', 'danger')

    return render_template('edit_user.html', user=user)


@app.route('/users/delete/<int:user_id>', methods=['POST'])
@role_required('admin')
def delete_user(user_id):
    """Delete a user. Method: POST. Accessible to Administrators only."""
    user = User.query.get_or_404(user_id)

    if user.id == session['user_id']:
        flash('You cannot delete your own account.', 'danger')
        return redirect(url_for('users'))

    if user.role == 'admin':
        other_admins = User.query.filter(User.role == 'admin', User.id != user.id).count()
        if other_admins == 0:
            flash('Cannot delete the last administrator account.', 'danger')
            return redirect(url_for('users'))

    has_history = (
        MaterialEntry.query.filter_by(entered_by=user.id).first() is not None
        or Reel.query.filter_by(received_by=user.id).first() is not None
        or ReelMovement.query.filter_by(performed_by=user.id).first() is not None
        or AuditLog.query.filter_by(user_id=user.id).first() is not None
        or PendingMasterData.query.filter(
            db.or_(PendingMasterData.submitted_by == user.id, PendingMasterData.reviewed_by == user.id)
        ).first() is not None
    )

    if has_history:
        flash(
            f'Cannot delete "{user.username}" — this user has existing activity records '
            f'(entries, approvals or audit history). Deactivate the account instead to preserve the audit trail.',
            'danger'
        )
        return redirect(url_for('users'))

    try:
        username = user.username
        role = user.role

        Notification.query.filter_by(user_id=user.id).delete()

        db.session.delete(user)

        # Log audit (recorded against the admin performing the deletion)
        log_audit('DELETE', 'users', user_id,
                 description=f'Deleted user: {username} ({role})')

        db.session.commit()
        flash(f'User "{username}" deleted successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting user: {str(e)}', 'danger')

    return redirect(url_for('users'))


@app.route('/users/<int:user_id>/reactivate', methods=['POST'])
@role_required('admin')
def reactivate_user(user_id):
    """Restore an inactive user's access. Method: POST. Accessible to Administrators only."""
    user = User.query.get_or_404(user_id)

    if user.is_active:
        flash(f'"{user.username}" is already active.', 'warning')
        return redirect(url_for('users'))

    user.is_active = True

    log_audit('UPDATE', 'users', user.id,
             old_value={'is_active': False},
             new_value={'is_active': True},
             description=f'Reactivated user: {user.username}')

    db.session.commit()
    flash(f'User "{user.username}" reactivated.', 'success')
    return redirect(url_for('users'))


@app.route('/users/<int:user_id>/activity')
@role_required('admin')
def user_activity(user_id):
    """View a user's full activity timeline (entries, approvals, audit history). Method: GET. Accessible to Administrators only."""
    user = User.query.get_or_404(user_id)
    events = get_user_activity(user_id)
    return render_template('user_activity.html', user=user, events=events)


# ============================================================================
# USER PROFILE (self-service)
# ============================================================================

@app.route('/profile')
@login_required
def profile():
    """View own profile: contact info, role, and password reset. Method: GET. Accessible to all logged-in roles."""
    user = User.query.get_or_404(session['user_id'])
    return render_template('profile.html', user=user)


@app.route('/profile/contact', methods=['POST'])
@login_required
def update_profile_contact():
    """Update own contact email. Method: POST. Accessible to all logged-in roles."""
    user = User.query.get_or_404(session['user_id'])

    old_email = user.email
    new_email = (request.form.get('email') or '').strip()

    user.email = new_email

    log_audit('UPDATE', 'users', user.id,
             old_value={'email': old_email},
             new_value={'email': new_email},
             description=f'{user.username} updated their own contact email')

    db.session.commit()
    flash('Contact details updated.', 'success')
    return redirect(url_for('profile'))


@app.route('/profile/password', methods=['POST'])
@login_required
def change_own_password():
    """Reset own password after verifying the current one. Method: POST. Accessible to all logged-in roles."""
    user = User.query.get_or_404(session['user_id'])

    current_password = request.form.get('current_password') or ''
    new_password = request.form.get('new_password') or ''
    confirm_password = request.form.get('confirm_password') or ''

    if not user.check_password(current_password):
        flash('Current password is incorrect.', 'danger')
        return redirect(url_for('profile'))

    if len(new_password) < 6:
        flash('New password must be at least 6 characters.', 'danger')
        return redirect(url_for('profile'))

    if new_password != confirm_password:
        flash('New password and confirmation do not match.', 'danger')
        return redirect(url_for('profile'))

    user.set_password(new_password)

    log_audit('UPDATE', 'users', user.id,
             description=f'{user.username} changed their own password')

    db.session.commit()
    flash('Password changed successfully.', 'success')
    return redirect(url_for('profile'))


# ============================================================================
# APPROVAL WORKFLOW
# ============================================================================

@app.route('/approvals')
@role_required('admin', 'manager')
def approvals():
    """Approval hub — split by type: new reels, production sends, production returns, and master data."""
    new_page    = request.args.get('new_page',    1, type=int)
    prod_page   = request.args.get('prod_page',   1, type=int)
    return_page = request.args.get('return_page', 1, type=int)
    md_page     = request.args.get('md_page',     1, type=int)
    app_page    = request.args.get('app_page',    1, type=int)
    rej_page    = request.args.get('rej_page',    1, type=int)
    per_page     = 10
    app_per_page = 20
    invoice_filter = request.args.get('invoice_filter', '').strip().lower()

    # ── New reels awaiting first approval ─────────────────────────────────────
    pending_new_all = Reel.query.filter_by(status=ReelStatus.PENDING_APPROVAL)\
        .order_by(Reel.created_at.asc()).all()

    if invoice_filter:
        pending_new_all = [r for r in pending_new_all
                           if invoice_filter in (r.invoice_number or '').lower()]

    new_total = len(pending_new_all)

    if invoice_filter:
        new_items       = pending_new_all
        new_page        = 1
        new_total_pages = 1
    else:
        new_total_pages = max(1, (new_total + per_page - 1) // per_page)
        new_page        = min(new_page, new_total_pages)
        new_items       = pending_new_all[(new_page - 1) * per_page: new_page * per_page]

    # ── Send-to-production requests awaiting approval ──────────────────────────
    pending_production_all = Reel.query.filter_by(status='pending_production')\
        .order_by(Reel.updated_at.asc()).all()
    prod_total       = len(pending_production_all)
    prod_total_pages = max(1, (prod_total + per_page - 1) // per_page)
    prod_page        = min(prod_page, prod_total_pages)
    prod_items       = pending_production_all[(prod_page - 1) * per_page: prod_page * per_page]

    # ── Return-from-production requests awaiting approval ─────────────────────
    pending_return_all = Reel.query.filter_by(status=ReelStatus.PENDING_RETURN)\
        .order_by(Reel.updated_at.asc()).all()
    return_data_all = []
    for reel in pending_return_all:
        mov = ReelMovement.query.filter_by(
            reel_id=reel.id, movement_type=MovementType.PENDING_RETURN_PRODUCTION
        ).order_by(ReelMovement.timestamp.desc()).first()
        return_data_all.append({
            'reel':         reel,
            'weight_used':  mov.weight_used if mov else 0,
            'remaining':    reel.current_weight - (mov.weight_used if mov else 0),
            'performed_by': mov.performed_by_user.full_name if mov and mov.performed_by_user else 'Unknown'
        })
    return_total       = len(return_data_all)
    return_total_pages = max(1, (return_total + per_page - 1) // per_page)
    return_page        = min(return_page, return_total_pages)
    return_items       = return_data_all[(return_page - 1) * per_page: return_page * per_page]

    reel_total = new_total + prod_total + return_total

    # ── Pending master data ────────────────────────────────────────────────────
    pending_md_all  = PendingMasterData.query.filter_by(status='pending')\
        .order_by(PendingMasterData.created_at.asc()).all()
    md_total        = len(pending_md_all)
    md_total_pages  = max(1, (md_total + per_page - 1) // per_page)
    md_page         = min(md_page, md_total_pages)
    pending_md      = pending_md_all[(md_page - 1) * per_page: md_page * per_page]

    # ── Approved history ───────────────────────────────────────────────────────
    approved_logs = AuditLog.query.filter_by(action='APPROVE', table_name='reel')\
        .order_by(AuditLog.timestamp.desc()).all()
    seen_ids = set()
    approved_items_all = []
    for log in approved_logs:
        if log.record_id and log.record_id not in seen_ids:
            reel = Reel.query.get(log.record_id)
            if reel:
                approved_items_all.append({'reel': reel, 'approved_at': log.timestamp})
                seen_ids.add(log.record_id)
    app_total       = len(approved_items_all)
    app_total_pages = max(1, (app_total + app_per_page - 1) // app_per_page)
    app_page        = min(app_page, app_total_pages)
    approved_items  = approved_items_all[(app_page - 1) * app_per_page: app_page * app_per_page]

    # ── Rejected reels ─────────────────────────────────────────────────────────
    rejected_all    = Reel.query.filter_by(status=ReelStatus.REJECTED)\
        .order_by(Reel.updated_at.desc()).all()
    rej_total       = len(rejected_all)
    rej_total_pages = max(1, (rej_total + app_per_page - 1) // app_per_page)
    rej_page        = min(rej_page, rej_total_pages)
    rejected_reels  = rejected_all[(rej_page - 1) * app_per_page: rej_page * app_per_page]

    return render_template('approvals.html',
                         new_items=new_items,
                         new_total=new_total,
                         new_page=new_page,
                         new_total_pages=new_total_pages,
                         invoice_filter=invoice_filter,
                         prod_items=prod_items,
                         prod_total=prod_total,
                         prod_page=prod_page,
                         prod_total_pages=prod_total_pages,
                         return_items=return_items,
                         return_total=return_total,
                         return_page=return_page,
                         return_total_pages=return_total_pages,
                         reel_total=reel_total,
                         pending_md=pending_md,
                         md_total=md_total,
                         md_page=md_page,
                         md_total_pages=md_total_pages,
                         approved_items=approved_items,
                         app_total=app_total,
                         app_page=app_page,
                         app_total_pages=app_total_pages,
                         rejected_reels=rejected_reels,
                         rej_total=rej_total,
                         rej_page=rej_page,
                         rej_total_pages=rej_total_pages)


@app.route('/reels/approve/<int:reel_id>', methods=['POST'])
@role_required('admin', 'manager')
def approve_reel(reel_id):
    """Approve a pending reel, production send, or production return"""
    reel = Reel.query.get_or_404(reel_id)
    tab = request.form.get('tab', 'new')

    if reel.status not in (ReelStatus.PENDING_APPROVAL, 'pending_production', ReelStatus.PENDING_RETURN):
        flash('Reel is not pending approval.', 'warning')
        return redirect(url_for('approvals', tab=tab))

    try:
        if reel.status == ReelStatus.PENDING_APPROVAL:
            reel.status = ReelStatus.IN_INVENTORY
            log_audit('APPROVE', 'reel', reel.id,
                     description=f'Approved new reel {reel.reel_id_number} (Added by {reel.received_by_user.username if reel.received_by_user else "Unknown"})')
            create_notification(
                reel.received_by,
                'Reel Approved',
                f'Your reel {reel.reel_id_number} has been approved and added to inventory.',
                'reel_approved', reel.id
            )
            flash(f'Reel {reel.reel_id_number} approved successfully.', 'success')

        elif reel.status == 'pending_production':
            reel.status = ReelStatus.IN_PRODUCTION
            mov = ReelMovement.query.filter_by(
                reel_id=reel.id, movement_type='pending_send_production'
            ).order_by(ReelMovement.timestamp.desc()).first()
            if mov:
                mov.movement_type = MovementType.SENT_TO_PRODUCTION
            log_audit('APPROVE', 'reel', reel.id,
                     description=f'Approved sending reel {reel.reel_id_number} to production')
            create_notification(
                reel.received_by,
                'Production Request Approved',
                f'Your request to send reel {reel.reel_id_number} to production has been approved.',
                'reel_approved', reel.id
            )
            flash(f'Reel {reel.reel_id_number} approved for production.', 'success')

        elif reel.status == ReelStatus.PENDING_RETURN:
            # Process the return with stored weight_used
            mov = ReelMovement.query.filter_by(
                reel_id=reel.id, movement_type=MovementType.PENDING_RETURN_PRODUCTION
            ).order_by(ReelMovement.timestamp.desc()).first()
            if mov:
                weight_used = mov.weight_used or 0
                remaining = reel.current_weight - weight_used
                if remaining <= 0:
                    reel.current_weight = 0
                    reel.status = ReelStatus.CONSUMED
                    mov.movement_type = MovementType.CONSUMED
                else:
                    reel.current_weight = remaining
                    reel.status = ReelStatus.IN_INVENTORY
                    mov.movement_type = MovementType.RETURNED_FROM_PRODUCTION
                mov.weight_after = reel.current_weight
                reel.current_machine_id = None
                log_audit('APPROVE', 'reel', reel.id,
                         description=f'Approved return of reel {reel.reel_id_number}. Used: {weight_used} kg, Remaining: {reel.current_weight} kg')
                create_notification(
                    reel.received_by,
                    'Return from Production Approved',
                    f'Return of reel {reel.reel_id_number} approved. Used: {round(weight_used)} kg.',
                    'reel_approved', reel.id
                )
                flash(f'Reel {reel.reel_id_number} return approved. Used: {weight_used} kg.', 'success')

        db.session.commit()

    except Exception as e:
        db.session.rollback()
        flash(f'Error approving reel: {str(e)}', 'danger')

    return redirect(url_for('approvals', tab=tab))


@app.route('/reels/reject/<int:reel_id>', methods=['POST'])
@role_required('admin', 'manager')
def reject_reel(reel_id):
    """Reject a pending action"""
    reel = Reel.query.get_or_404(reel_id)
    tab = request.form.get('tab', 'new')

    if reel.status not in (ReelStatus.PENDING_APPROVAL, 'pending_production', ReelStatus.PENDING_RETURN):
        flash('Reel is not pending approval.', 'warning')
        return redirect(url_for('approvals', tab=tab))

    try:
        reason = request.form.get('rejection_reason', '').strip()
        reel_id_num = reel.reel_id_number
        submitter_id = reel.received_by

        if reel.status == ReelStatus.PENDING_APPROVAL:
            reel.status = ReelStatus.REJECTED
            reel.rejection_reason = reason or None
            log_audit('REJECT', 'reel', reel.id,
                     description=f'Rejected new reel {reel_id_num}. Reason: {reason}')
            reason_text = f' Reason: {reason}' if reason else ''
            create_notification(
                submitter_id,
                'Reel Rejected',
                f'Your reel {reel_id_num} was rejected.{reason_text} Review and edit it to resubmit.',
                'reel_rejected',
                reel.id
            )
            flash(f'Reel {reel_id_num} rejected.', 'success')

        elif reel.status == 'pending_production':
            ReelMovement.query.filter_by(
                reel_id=reel.id, movement_type='pending_send_production'
            ).delete()
            reel.status = ReelStatus.IN_INVENTORY
            log_audit('REJECT', 'reel', reel.id,
                     description=f'Rejected sending reel {reel_id_num} to production. Reason: {reason}')
            reason_text = f' Reason: {reason}' if reason else ''
            create_notification(
                submitter_id,
                'Production Request Rejected',
                f'Your request to send reel {reel_id_num} to production was rejected.{reason_text}',
                'reel_rejected', reel.id
            )
            flash(f'Send to production rejected for reel {reel_id_num}.', 'success')

        elif reel.status == ReelStatus.PENDING_RETURN:
            ReelMovement.query.filter_by(
                reel_id=reel.id, movement_type=MovementType.PENDING_RETURN_PRODUCTION
            ).delete()
            reel.status = ReelStatus.IN_PRODUCTION
            log_audit('REJECT', 'reel', reel.id,
                     description=f'Rejected return of reel {reel_id_num} from production. Reason: {reason}')
            reason_text = f' Reason: {reason}' if reason else ''
            create_notification(
                submitter_id,
                'Return from Production Rejected',
                f'Your return request for reel {reel_id_num} was rejected.{reason_text}',
                'reel_rejected', reel.id
            )
            flash(f'Return from production rejected for reel {reel_id_num}.', 'success')

        db.session.commit()

    except Exception as e:
        db.session.rollback()
        flash(f'Error rejecting: {str(e)}', 'danger')

    return redirect(url_for('approvals', tab=tab))


@app.route('/reels/approve-bulk', methods=['POST'])
@role_required('admin', 'manager')
def approve_bulk():
    """Bulk-approve all PENDING_APPROVAL reels matching an invoice number and/or reel size."""
    invoice_number = request.form.get('invoice_number', '').strip()
    reel_size = request.form.get('reel_size', '').strip()
    tab = request.form.get('tab', 'new')

    if not invoice_number and not reel_size:
        flash('Please enter an invoice number or select a reel size to bulk approve.', 'warning')
        return redirect(url_for('approvals', tab=tab))

    query = Reel.query.filter_by(status=ReelStatus.PENDING_APPROVAL)
    if invoice_number:
        query = query.filter(Reel.invoice_number.ilike(f'%{invoice_number}%'))
    if reel_size:
        query = query.filter(Reel.reel_width == float(reel_size))

    reels = query.all()
    if not reels:
        flash('No pending reels found matching those criteria.', 'warning')
        return redirect(url_for('approvals', tab=tab))

    try:
        for reel in reels:
            reel.status = ReelStatus.IN_INVENTORY
            log_audit('APPROVE', 'reel', reel.id,
                     description=f'Bulk approved reel {reel.reel_id_number}')
            create_notification(
                reel.received_by,
                'Reel Approved',
                f'Your reel {reel.reel_id_number} has been approved and added to inventory.',
                'reel_approved', reel.id
            )
        db.session.commit()
        flash(f'{len(reels)} reel(s) approved successfully.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error during bulk approval: {str(e)}', 'danger')

    return redirect(url_for('approvals', tab=tab))


@app.route('/reels/approve-selected', methods=['POST'])
@role_required('admin', 'manager')
def approve_selected():
    """Approve multiple selected reels from the approvals page checkboxes.

    Accepts a list of reel_ids via POST and a tab param for redirect.
    Handles all three pending statuses: PENDING_APPROVAL, pending_production, PENDING_RETURN.
    """
    reel_ids = request.form.getlist('reel_ids', type=int)
    tab = request.form.get('tab', 'new')

    if not reel_ids:
        flash('No reels selected.', 'warning')
        return redirect(url_for('approvals', tab=tab))

    approved = skipped = 0
    try:
        for reel_id in reel_ids:
            reel = Reel.query.get(reel_id)
            if not reel:
                skipped += 1
                continue

            if reel.status == ReelStatus.PENDING_APPROVAL:
                reel.status = ReelStatus.IN_INVENTORY
                log_audit('APPROVE', 'reel', reel.id,
                         description=f'Approved new reel {reel.reel_id_number} (multi-select)')
                create_notification(
                    reel.received_by, 'Reel Approved',
                    f'Your reel {reel.reel_id_number} has been approved and added to inventory.',
                    'reel_approved', reel.id)
                approved += 1

            elif reel.status == 'pending_production':
                reel.status = ReelStatus.IN_PRODUCTION
                mov = ReelMovement.query.filter_by(
                    reel_id=reel.id, movement_type='pending_send_production'
                ).order_by(ReelMovement.timestamp.desc()).first()
                if mov:
                    mov.movement_type = MovementType.SENT_TO_PRODUCTION
                log_audit('APPROVE', 'reel', reel.id,
                         description=f'Approved sending reel {reel.reel_id_number} to production (multi-select)')
                create_notification(
                    reel.received_by, 'Production Request Approved',
                    f'Your request to send reel {reel.reel_id_number} to production has been approved.',
                    'reel_approved', reel.id)
                approved += 1

            elif reel.status == ReelStatus.PENDING_RETURN:
                mov = ReelMovement.query.filter_by(
                    reel_id=reel.id, movement_type=MovementType.PENDING_RETURN_PRODUCTION
                ).order_by(ReelMovement.timestamp.desc()).first()
                if mov:
                    weight_used = mov.weight_used or 0
                    remaining = reel.current_weight - weight_used
                    if remaining <= 0:
                        reel.current_weight = 0
                        reel.status = ReelStatus.CONSUMED
                        mov.movement_type = MovementType.CONSUMED
                    else:
                        reel.current_weight = remaining
                        reel.status = ReelStatus.IN_INVENTORY
                        mov.movement_type = MovementType.RETURNED_FROM_PRODUCTION
                    mov.weight_after = reel.current_weight
                    reel.current_machine_id = None
                    log_audit('APPROVE', 'reel', reel.id,
                             description=f'Approved return of reel {reel.reel_id_number} (multi-select). Used: {weight_used} kg')
                    create_notification(
                        reel.received_by, 'Return from Production Approved',
                        f'Return of reel {reel.reel_id_number} approved. Used: {round(weight_used)} kg.',
                        'reel_approved', reel.id)
                    approved += 1
                else:
                    skipped += 1
            else:
                skipped += 1

        db.session.commit()
        msg = f'{approved} reel(s) approved successfully.'
        if skipped:
            msg += f' {skipped} skipped (status mismatch).'
        flash(msg, 'success' if approved else 'warning')

    except Exception as e:
        db.session.rollback()
        flash(f'Error approving reels: {str(e)}', 'danger')

    return redirect(url_for('approvals', tab=tab))


# ============================================================================
# NOTIFICATION ROUTES
# ============================================================================

@app.route('/api/notifications/unread')
@login_required
def api_notifications_unread():
    """Return unread notification count and recent items for the navbar bell."""
    user_id = session['user_id']
    unread = Notification.query.filter_by(user_id=user_id, is_read=False)\
        .order_by(Notification.created_at.desc()).limit(10).all()
    return jsonify({
        'count': len(unread),
        'items': [{
            'id': n.id,
            'title': n.title,
            'message': n.message,
            'notif_type': n.notif_type,
            'related_id': n.related_id,
            'created_at': n.created_at.strftime('%Y-%m-%d %H:%M')
        } for n in unread]
    })


@app.route('/notifications/read/<int:notif_id>', methods=['POST'])
@login_required
def mark_notification_read(notif_id):
    """Mark a single notification as read (only the owner can mark their own)."""
    n = Notification.query.get_or_404(notif_id)
    if n.user_id != session['user_id']:
        return jsonify({'error': 'Forbidden'}), 403
    n.is_read = True
    db.session.commit()
    return jsonify({'ok': True})


@app.route('/notifications/read-all', methods=['POST'])
@login_required
def mark_all_notifications_read():
    """Mark all of the current user's notifications as read."""
    Notification.query.filter_by(user_id=session['user_id'], is_read=False)\
        .update({'is_read': True})
    db.session.commit()
    return redirect(url_for('notifications_page'))


@app.route('/notifications')
@login_required
def notifications_page():
    """Full notification centre for the current user."""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    user_id = session['user_id']
    all_notifs = Notification.query.filter_by(user_id=user_id)\
        .order_by(Notification.created_at.desc()).all()
    total = len(all_notifs)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = min(page, total_pages)
    notifs = all_notifs[(page - 1) * per_page: page * per_page]
    unread_count = Notification.query.filter_by(user_id=user_id, is_read=False).count()
    return render_template('notifications.html',
                         notifications=notifs,
                         total=total,
                         page=page,
                         total_pages=total_pages,
                         unread_count=unread_count)


@app.route('/my/notifications')
@role_required('admin', 'manager', 'operator')
def my_notifications():
    """Operator's personal tracker of their own pending submissions.

    Method: GET. Accessible to Operators (and admins/managers for visibility).
    Two tabs:
      1. Approvals  — reels and master-data suggestions the user submitted that
                      are awaiting an approval decision.
      2. Production — reels the user sent to production: still pending approval,
                      and those already approved and now in production.
    Each section is independently paginated via pr_page/pm_page/ip_page/pp_page params.
    """
    uid = session['user_id']
    per_page = 10

    # ── Tab 1: pending approval items the user submitted ──────────────────
    all_pending_reels = Reel.query.filter(
        Reel.received_by == uid,
        Reel.status.in_([ReelStatus.PENDING_APPROVAL, ReelStatus.NEEDS_REVISION])
    ).order_by(Reel.created_at.desc()).all()

    all_pending_master = PendingMasterData.query.filter_by(
        submitted_by=uid, status='pending'
    ).order_by(PendingMasterData.created_at.desc()).all()

    # ── Tab 2: production items the user sent ─────────────────────────────
    all_pending_production = Reel.query.filter(
        Reel.id.in_(
            db.session.query(ReelMovement.reel_id).filter(
                ReelMovement.performed_by == uid,
                ReelMovement.movement_type == 'pending_send_production'
            )
        ),
        Reel.status == 'pending_production'
    ).order_by(Reel.updated_at.desc()).all()

    all_in_production = Reel.query.filter(
        Reel.id.in_(
            db.session.query(ReelMovement.reel_id).filter(
                ReelMovement.performed_by == uid,
                ReelMovement.movement_type == MovementType.SENT_TO_PRODUCTION
            )
        ),
        Reel.status == ReelStatus.IN_PRODUCTION
    ).order_by(Reel.updated_at.desc()).all()

    # ── Pagination ────────────────────────────────────────────────────────
    pr_total = len(all_pending_reels)
    pm_total = len(all_pending_master)
    ip_total = len(all_in_production)
    pp_total = len(all_pending_production)

    pr_total_pages = max(1, (pr_total + per_page - 1) // per_page)
    pm_total_pages = max(1, (pm_total + per_page - 1) // per_page)
    ip_total_pages = max(1, (ip_total + per_page - 1) // per_page)
    pp_total_pages = max(1, (pp_total + per_page - 1) // per_page)

    pr_page = min(max(1, request.args.get('pr_page', 1, type=int)), pr_total_pages)
    pm_page = min(max(1, request.args.get('pm_page', 1, type=int)), pm_total_pages)
    ip_page = min(max(1, request.args.get('ip_page', 1, type=int)), ip_total_pages)
    pp_page = min(max(1, request.args.get('pp_page', 1, type=int)), pp_total_pages)

    pending_reels      = all_pending_reels     [(pr_page - 1) * per_page : pr_page * per_page]
    pending_master     = all_pending_master    [(pm_page - 1) * per_page : pm_page * per_page]
    in_production      = all_in_production     [(ip_page - 1) * per_page : ip_page * per_page]
    pending_production = all_pending_production[(pp_page - 1) * per_page : pp_page * per_page]

    return render_template('operator_notifications.html',
                         pending_reels=pending_reels,
                         pr_total=pr_total, pr_page=pr_page, pr_total_pages=pr_total_pages,
                         pending_master=pending_master,
                         pm_total=pm_total, pm_page=pm_page, pm_total_pages=pm_total_pages,
                         in_production=in_production,
                         ip_total=ip_total, ip_page=ip_page, ip_total_pages=ip_total_pages,
                         pending_production=pending_production,
                         pp_total=pp_total, pp_page=pp_page, pp_total_pages=pp_total_pages)


# ============================================================================
# MASTER DATA SUGGESTIONS (Operator-accessible)
# ============================================================================

@app.route('/master-data/suggest', methods=['GET', 'POST'])
@role_required('admin', 'manager', 'operator')
def suggest_master_data():
    """Operator form to suggest new vendor, material type, or GSM grade."""
    data_type = request.args.get('type', 'vendor')
    if data_type not in ('vendor', 'material_type', 'grade', 'reel_width'):
        data_type = 'vendor'

    if request.method == 'POST':
        try:
            data_type = request.form.get('data_type', 'vendor')
            name = (request.form.get('name') or '').strip()
            description = request.form.get('description', '').strip()
            gsm_value_raw = request.form.get('gsm_value', '').strip()
            gsm_value = float(gsm_value_raw) if gsm_value_raw else None

            if not name:
                flash('Name is required.', 'danger')
                return redirect(url_for('suggest_master_data', type=data_type))

            # Check for duplicate name in existing active records
            duplicate = False
            if data_type == 'vendor':
                duplicate = Vendor.query.filter_by(name=name).first() is not None
            elif data_type == 'material_type':
                duplicate = MaterialType.query.filter_by(name=name).first() is not None
            elif data_type == 'grade':
                duplicate = GSMGrade.query.filter_by(name=name).first() is not None

            if duplicate:
                flash(f'A {data_type.replace("_", " ")} with this name already exists.', 'danger')
                return redirect(url_for('suggest_master_data', type=data_type))

            # Check for duplicate pending suggestion
            dup_pending = PendingMasterData.query.filter_by(
                data_type=data_type, name=name, status='pending'
            ).first()
            if dup_pending:
                flash('A suggestion with this name is already pending approval.', 'warning')
                return redirect(url_for('suggest_master_data', type=data_type))

            suggestion = PendingMasterData(
                data_type=data_type,
                name=name,
                gsm_value=gsm_value,
                description=description,
                submitted_by=session['user_id']
            )
            db.session.add(suggestion)
            db.session.flush()

            log_audit('CREATE', 'pending_master_data', suggestion.id,
                     description=f'Suggested new {data_type}: {name}')

            # Notify all admins and managers
            reviewers = User.query.filter(
                User.role.in_(['admin', 'manager']), User.is_active == True
            ).all()
            submitter_name = session.get('full_name', 'An operator')
            for reviewer in reviewers:
                create_notification(
                    reviewer.id,
                    f'New {data_type.replace("_", " ").title()} Suggestion',
                    f'{submitter_name} suggested a new {data_type.replace("_", " ")}: "{name}". Review it in the Approvals page.',
                    'master_pending', suggestion.id
                )

            db.session.commit()
            flash(f'Your suggestion for "{name}" has been submitted for approval.', 'success')
            return redirect(url_for('my_suggestions'))

        except Exception as e:
            db.session.rollback()
            flash(f'Error submitting suggestion: {str(e)}', 'danger')

    return render_template('suggest_master_data.html', data_type=data_type,
                         gsm_values=GSM_VALUES)


@app.route('/master-data/my-suggestions')
@role_required('admin', 'manager', 'operator')
def my_suggestions():
    """List the current user's master data suggestions."""
    suggestions = PendingMasterData.query.filter_by(submitted_by=session['user_id'])\
        .order_by(PendingMasterData.created_at.desc()).all()
    return render_template('my_suggestions.html', suggestions=suggestions)


@app.route('/master-data/approve/<int:suggestion_id>', methods=['POST'])
@role_required('admin', 'manager')
def approve_master_data(suggestion_id):
    """Approve a pending master data suggestion and create the real record."""
    suggestion = PendingMasterData.query.get_or_404(suggestion_id)
    tab = request.form.get('tab', 'md')

    if suggestion.status != 'pending':
        flash('This suggestion has already been reviewed.', 'warning')
        return redirect(url_for('approvals', tab=tab))

    try:
        suggestion.status = 'approved'
        suggestion.reviewed_by = session['user_id']
        suggestion.reviewed_at = _utcnow()

        if suggestion.data_type == 'vendor':
            record = Vendor(name=suggestion.name, description=suggestion.description)
            db.session.add(record)
        elif suggestion.data_type == 'material_type':
            record = MaterialType(name=suggestion.name, description=suggestion.description)
            db.session.add(record)
        elif suggestion.data_type == 'grade':
            record = GSMGrade(
                name=suggestion.name,
                gsm_value=suggestion.gsm_value,
                description=suggestion.description
            )
            db.session.add(record)
        elif suggestion.data_type == 'reel_width':
            width_val = float(suggestion.name)
            if not ReelWidth.query.filter_by(width_mm=width_val).first():
                db.session.add(ReelWidth(width_mm=width_val))

        log_audit('APPROVE', 'pending_master_data', suggestion.id,
                 description=f'Approved {suggestion.data_type}: {suggestion.name}')

        create_notification(
            suggestion.submitted_by,
            f'{suggestion.data_type.replace("_", " ").title()} Suggestion Approved',
            f'Your suggestion "{suggestion.name}" has been approved and added to the system.',
            'master_approved', suggestion.id
        )

        db.session.commit()
        flash(f'"{suggestion.name}" approved and added to {suggestion.data_type.replace("_", " ")} list.', 'success')

    except Exception as e:
        db.session.rollback()
        flash(f'Error approving suggestion: {str(e)}', 'danger')

    return redirect(url_for('approvals', tab=tab))


@app.route('/master-data/reject/<int:suggestion_id>', methods=['POST'])
@role_required('admin', 'manager')
def reject_master_data(suggestion_id):
    """Reject a pending master data suggestion."""
    suggestion = PendingMasterData.query.get_or_404(suggestion_id)
    tab = request.form.get('tab', 'md')

    if suggestion.status != 'pending':
        flash('This suggestion has already been reviewed.', 'warning')
        return redirect(url_for('approvals', tab=tab))

    try:
        reason = request.form.get('rejection_reason', '').strip()
        suggestion.status = 'rejected'
        suggestion.rejection_reason = reason
        suggestion.reviewed_by = session['user_id']
        suggestion.reviewed_at = _utcnow()

        log_audit('REJECT', 'pending_master_data', suggestion.id,
                 description=f'Rejected {suggestion.data_type}: {suggestion.name}. Reason: {reason}')

        reason_text = f' Reason: {reason}' if reason else ''
        create_notification(
            suggestion.submitted_by,
            f'{suggestion.data_type.replace("_", " ").title()} Suggestion Rejected',
            f'Your suggestion "{suggestion.name}" was not approved.{reason_text}',
            'master_rejected', suggestion.id
        )

        db.session.commit()
        flash(f'Suggestion "{suggestion.name}" rejected.', 'info')

    except Exception as e:
        db.session.rollback()
        flash(f'Error rejecting suggestion: {str(e)}', 'danger')

    return redirect(url_for('approvals', tab=tab))


@app.route('/reels/revisit/<int:reel_id>', methods=['POST'])
@role_required('admin', 'manager')
def revisit_reel(reel_id):
    """Return a pending reel to the operator for corrections, preserving the record."""
    reel = Reel.query.get_or_404(reel_id)
    tab = request.form.get('tab', 'new')

    if reel.status != ReelStatus.PENDING_APPROVAL:
        flash('Only new reels in pending approval can be sent back for revision.', 'warning')
        return redirect(url_for('approvals', tab=tab))

    try:
        reason = request.form.get('revisit_reason', '').strip()
        reel.status = ReelStatus.NEEDS_REVISION
        log_audit('UPDATE', 'reel', reel.id,
                 description=f'Sent reel {reel.reel_id_number} back for revision. Reason: {reason}')
        reason_text = f' Reason: {reason}' if reason else ''
        create_notification(
            reel.received_by,
            'Reel Needs Revision',
            f'Your reel {reel.reel_id_number} has been returned for corrections. Please edit and resubmit.{reason_text}',
            'reel_revisit', reel.id
        )
        db.session.commit()
        flash(f'Reel {reel.reel_id_number} returned to operator for revision.', 'info')

    except Exception as e:
        db.session.rollback()
        flash(f'Error sending reel for revision: {str(e)}', 'danger')

    return redirect(url_for('approvals', tab=tab))


# ============================================================================
# REPORTS
# ============================================================================

@app.route('/reports')
@login_required
def reports():
    """Reports menu"""
    return render_template('reports.html')


@app.route('/reports/daily', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def daily_report():
    """Daily report showing reel activity for a date range with vendor filter"""
    # POST → redirect to GET so page numbers work cleanly in the URL
    if request.method == 'POST':
        return redirect(url_for('daily_report',
                                date_from=request.form.get('date_from'),
                                date_to=request.form.get('date_to'),
                                vendor_id=request.form.get('vendor_id') or None))

    vendors = Vendor.query.filter_by(is_active=True).order_by(Vendor.name).all()

    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    vendor_id = request.args.get('vendor_id')
    page_received = request.args.get('page_received', 1, type=int)
    page_movements = request.args.get('page_movements', 1, type=int)
    per_page = 50

    reels_received_all = []
    reels_sent = []
    reels_returned = []
    reels_consumed = []
    total_weight_received = 0
    total_weight_consumed = 0
    daily_breakdown = []

    # Pagination state
    received_total = 0
    received_pages = 1
    reels_received = []
    movements_all = []
    movements_total = 0
    movements_pages = 1
    movements_page_items = []

    if not date_from:
        today = _utcnow().date()
        date_from = today.strftime('%Y-%m-%d')
        date_to = today.strftime('%Y-%m-%d')

    if date_from and date_to:
        date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
        date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()

        if date_to_obj < date_from_obj:
            flash('End date must be after start date.', 'danger')
            return render_template('daily_report.html',
                                   date_from=date_from, date_to=date_to,
                                   vendor_id=vendor_id, vendors=vendors,
                                   reels_received=[], reels_sent=[],
                                   reels_returned=[], reels_consumed=[],
                                   total_weight_received=0, total_weight_consumed=0,
                                   daily_breakdown=[],
                                   received_total=0, received_pages=1, page_received=1,
                                   movements_total=0, movements_pages=1, page_movements=1,
                                   movements_page_items=[])

        range_start = datetime.combine(date_from_obj, datetime.min.time())
        range_end = datetime.combine(date_to_obj, datetime.max.time())

        # Reels received — fetch all for totals, then slice for display
        received_query = Reel.query.filter(
            Reel.date_received >= date_from_obj,
            Reel.date_received <= date_to_obj
        )
        if vendor_id:
            received_query = received_query.filter(Reel.vendor_id == vendor_id)
        reels_received_all = received_query.order_by(Reel.reel_id_number).all()
        total_weight_received = sum(r.initial_weight for r in reels_received_all)
        received_total = len(reels_received_all)
        received_pages = max(1, (received_total + per_page - 1) // per_page)
        page_received = min(page_received, received_pages)
        reels_received = reels_received_all[(page_received - 1) * per_page: page_received * per_page]

        # Movements: sent to production
        sent_query = ReelMovement.query.join(Reel).filter(
            ReelMovement.movement_type == MovementType.SENT_TO_PRODUCTION,
            ReelMovement.timestamp >= range_start,
            ReelMovement.timestamp <= range_end
        )
        if vendor_id:
            sent_query = sent_query.filter(Reel.vendor_id == vendor_id)
        reels_sent = sent_query.all()

        # Movements: returned from production
        returned_query = ReelMovement.query.join(Reel).filter(
            ReelMovement.movement_type == MovementType.RETURNED_FROM_PRODUCTION,
            ReelMovement.timestamp >= range_start,
            ReelMovement.timestamp <= range_end
        )
        if vendor_id:
            returned_query = returned_query.filter(Reel.vendor_id == vendor_id)
        reels_returned = returned_query.order_by(ReelMovement.timestamp).all()

        # Movements: consumed
        consumed_query = ReelMovement.query.join(Reel).filter(
            ReelMovement.movement_type == MovementType.CONSUMED,
            ReelMovement.timestamp >= range_start,
            ReelMovement.timestamp <= range_end
        )
        if vendor_id:
            consumed_query = consumed_query.filter(Reel.vendor_id == vendor_id)
        reels_consumed = consumed_query.order_by(ReelMovement.timestamp).all()

        total_weight_consumed = sum(m.weight_used for m in reels_returned) + \
                                sum(m.weight_used for m in reels_consumed)

        # Paginate returned + consumed together
        movements_all = reels_returned + reels_consumed
        movements_all.sort(key=lambda m: m.timestamp)
        movements_total = len(movements_all)
        movements_pages = max(1, (movements_total + per_page - 1) // per_page)
        page_movements = min(page_movements, movements_pages)
        movements_page_items = movements_all[(page_movements - 1) * per_page: page_movements * per_page]

        # Daily breakdown (aggregated — never paginated)
        daily_query = db.session.query(
            Reel.date_received,
            func.count(Reel.id).label('reel_count'),
            func.sum(Reel.initial_weight).label('total_weight')
        ).filter(
            Reel.date_received >= date_from_obj,
            Reel.date_received <= date_to_obj
        )
        if vendor_id:
            daily_query = daily_query.filter(Reel.vendor_id == vendor_id)
        daily_breakdown = daily_query.group_by(
            Reel.date_received
        ).order_by(
            Reel.date_received
        ).all()

    return render_template('daily_report.html',
                           date_from=date_from,
                           date_to=date_to,
                           vendor_id=vendor_id,
                           vendors=vendors,
                           reels_received=reels_received,
                           reels_sent=reels_sent,
                           reels_returned=reels_returned,
                           reels_consumed=reels_consumed,
                           total_weight_received=total_weight_received,
                           total_weight_consumed=total_weight_consumed,
                           daily_breakdown=daily_breakdown,
                           received_total=received_total,
                           received_pages=received_pages,
                           page_received=page_received,
                           movements_all=movements_all,
                           movements_total=movements_total,
                           movements_pages=movements_pages,
                           page_movements=page_movements,
                           movements_page_items=movements_page_items)


@app.route('/reports/monthly', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def monthly_report():
    """Monthly report with aggregated reel data"""
    import calendar

    report_year = None
    report_month = None
    reels_received_count = 0
    total_weight_received = 0
    total_weight_consumed = 0
    vendor_totals = []
    material_type_totals = []
    daily_data = []

    year_val = request.form.get('report_year') or request.args.get('year')
    month_val = request.form.get('report_month') or request.args.get('month')
    if year_val and month_val:
        try:
            report_year = int(year_val)
            report_month = int(month_val)
            if not (2000 <= report_year <= 2100 and 1 <= report_month <= 12):
                raise ValueError
        except (ValueError, TypeError):
            flash('Invalid year or month selected.', 'warning')
            return redirect(url_for('monthly_report'))

        # Month date range
        _, last_day = calendar.monthrange(report_year, report_month)
        month_start = datetime(report_year, report_month, 1).date()
        month_end = datetime(report_year, report_month, last_day).date()

        # Reels received this month
        reels_received_count = Reel.query.filter(
            Reel.date_received >= month_start,
            Reel.date_received <= month_end
        ).count()

        total_weight_received = db.session.query(
            func.sum(Reel.initial_weight)
        ).filter(
            Reel.date_received >= month_start,
            Reel.date_received <= month_end
        ).scalar() or 0

        # Total weight consumed this month (from return/consumed movements)
        month_start_dt = datetime.combine(month_start, datetime.min.time())
        month_end_dt = datetime.combine(month_end, datetime.max.time())

        total_weight_consumed = db.session.query(
            func.sum(ReelMovement.weight_used)
        ).filter(
            ReelMovement.movement_type.in_([MovementType.RETURNED_FROM_PRODUCTION, MovementType.CONSUMED]),
            ReelMovement.timestamp >= month_start_dt,
            ReelMovement.timestamp <= month_end_dt
        ).scalar() or 0

        # Vendor totals (reels received this month)
        vendor_totals = db.session.query(
            Vendor.name,
            func.count(Reel.id).label('reel_count'),
            func.sum(Reel.initial_weight).label('total_weight')
        ).join(
            Reel, Vendor.id == Reel.vendor_id
        ).filter(
            Reel.date_received >= month_start,
            Reel.date_received <= month_end
        ).group_by(
            Vendor.name
        ).order_by(
            func.sum(Reel.initial_weight).desc()
        ).all()

        # Material type totals (reels received this month)
        material_type_totals = db.session.query(
            MaterialType.name,
            func.count(Reel.id).label('reel_count'),
            func.sum(Reel.initial_weight).label('total_weight')
        ).join(
            Reel, MaterialType.id == Reel.material_type_id
        ).filter(
            Reel.date_received >= month_start,
            Reel.date_received <= month_end
        ).group_by(
            MaterialType.name
        ).order_by(
            func.sum(Reel.initial_weight).desc()
        ).all()

        # Daily breakdown (reels received per day)
        daily_data = db.session.query(
            Reel.date_received,
            func.count(Reel.id).label('reel_count'),
            func.sum(Reel.initial_weight).label('total_weight')
        ).filter(
            Reel.date_received >= month_start,
            Reel.date_received <= month_end
        ).group_by(
            Reel.date_received
        ).order_by(
            Reel.date_received
        ).all()
    else:
        now = _utcnow()
        report_year = now.year
        report_month = now.month

    return render_template('monthly_report.html',
                         report_year=report_year,
                         report_month=report_month,
                         reels_received_count=reels_received_count,
                         total_weight_received=total_weight_received,
                         total_weight_consumed=total_weight_consumed,
                         vendor_totals=vendor_totals,
                         material_type_totals=material_type_totals,
                         daily_data=daily_data)


@app.route('/reports/audit')
@role_required('admin', 'manager')
def audit_report():
    """Audit log report (Manager/Admin only)"""
    # Get filter parameters
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    user_id = request.args.get('user_id')
    action = request.args.get('action')

    # Build query
    query = AuditLog.query

    if date_from:
        query = query.filter(AuditLog.timestamp >= datetime.strptime(date_from, '%Y-%m-%d'))
    if date_to:
        query = query.filter(AuditLog.timestamp <= datetime.strptime(date_to + ' 23:59:59', '%Y-%m-%d %H:%M:%S'))
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    if action:
        query = query.filter(AuditLog.action == action)

    # Get audit logs
    logs = query.order_by(AuditLog.timestamp.desc()).limit(500).all()

    # Get users for filter
    users_list = User.query.order_by(User.username).all()

    return render_template('audit_report.html',
                         logs=logs,
                         users=users_list)


@app.route('/reports/vendor', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def vendor_report():
    """Vendor report with reel counts and weights by Material Type, GSM, and Width"""
    from collections import defaultdict

    vendor = None
    vendor_id = None
    date_from = None
    date_to = None
    report_data = []
    grand_total_weight = 0
    reel_count = 0

    # Get filter parameters from POST or GET
    if request.method == 'POST':
        vendor_id = request.form.get('vendor_id')
        date_from = request.form.get('date_from')
        date_to = request.form.get('date_to')
    else:
        vendor_id = request.args.get('vendor_id')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')

    # Get vendors list for dropdown
    vendors = Vendor.query.filter_by(is_active=True).order_by(Vendor.name).all()

    # Process report if vendor is selected
    if vendor_id:
        vendor = Vendor.query.get(vendor_id)

        if not vendor:
            flash('Vendor not found.', 'danger')
            return redirect(url_for('vendor_report'))

        # Validate date range
        if date_from and date_to:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()
            if date_to_obj < date_from_obj:
                flash('End date must be after start date.', 'danger')
                return render_template('vendor_report.html',
                                     vendors=vendors,
                                     vendor=vendor,
                                     vendor_id=vendor_id,
                                     date_from=date_from,
                                     date_to=date_to)

        # Build query for reels
        query = db.session.query(
            MaterialType.name.label('material_type'),
            GSMGrade.gsm_value.label('gsm'),
            Reel.reel_width,
            func.count(Reel.id).label('reel_count'),
            func.sum(Reel.initial_weight).label('total_weight')
        ).join(
            MaterialType, Reel.material_type_id == MaterialType.id
        ).join(
            GSMGrade, Reel.grade_id == GSMGrade.id
        ).filter(
            Reel.vendor_id == vendor_id
        )

        # Apply date filters if provided
        if date_from:
            query = query.filter(Reel.date_received >= datetime.strptime(date_from, '%Y-%m-%d').date())
        if date_to:
            query = query.filter(Reel.date_received <= datetime.strptime(date_to, '%Y-%m-%d').date())

        # Group and order
        entries = query.group_by(
            MaterialType.name,
            GSMGrade.gsm_value,
            Reel.reel_width
        ).order_by(
            MaterialType.name,
            GSMGrade.gsm_value,
            Reel.reel_width
        ).all()

        # Get reel count
        count_query = Reel.query.filter(Reel.vendor_id == vendor_id)
        if date_from:
            count_query = count_query.filter(Reel.date_received >= datetime.strptime(date_from, '%Y-%m-%d').date())
        if date_to:
            count_query = count_query.filter(Reel.date_received <= datetime.strptime(date_to, '%Y-%m-%d').date())
        reel_count = count_query.count()

        # Build hierarchical data structure
        hierarchy = defaultdict(lambda: defaultdict(list))

        for entry in entries:
            material_type = entry.material_type
            gsm = entry.gsm
            reel_width = entry.reel_width
            count = int(entry.reel_count)
            weight = float(entry.total_weight)

            hierarchy[material_type][gsm].append({
                'reel_width': reel_width,
                'reel_count': count,
                'total_weight': weight
            })
            grand_total_weight += weight

        # Structure data with totals
        for material_type, gsm_dict in sorted(hierarchy.items()):
            material_total = 0
            material_reel_count = 0
            gsm_breakdowns = []

            for gsm, reel_widths in sorted(gsm_dict.items()):
                gsm_total = sum(item['total_weight'] for item in reel_widths)
                gsm_reel_count = sum(item['reel_count'] for item in reel_widths)
                material_total += gsm_total
                material_reel_count += gsm_reel_count

                gsm_breakdowns.append({
                    'gsm': gsm,
                    'reel_widths': sorted(reel_widths, key=lambda x: x['reel_width']),
                    'gsm_total': gsm_total,
                    'gsm_reel_count': gsm_reel_count
                })

            report_data.append({
                'material_type': material_type,
                'material_total': material_total,
                'material_reel_count': material_reel_count,
                'gsm_breakdowns': gsm_breakdowns
            })

    return render_template('vendor_report.html',
                         vendors=vendors,
                         vendor=vendor,
                         vendor_id=vendor_id,
                         date_from=date_from,
                         date_to=date_to,
                         report_data=report_data,
                         grand_total_weight=grand_total_weight,
                         reel_count=reel_count)


@app.route('/reports/production', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def production_report():
    """Production report showing current productions and production history."""
    date_from = request.form.get('date_from') or request.args.get('date_from') or ''
    date_to = request.form.get('date_to') or request.args.get('date_to') or ''

    # Default: current month
    if not date_from or not date_to:
        now = _utcnow()
        date_from = now.strftime('%Y-%m-01')
        date_to = now.strftime('%Y-%m-%d')

    date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
    date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()

    if date_to_obj < date_from_obj:
        flash('End date must be after start date.', 'danger')
        return render_template('production_report.html',
                             date_from=date_from, date_to=date_to,
                             current_reels=[], history=[], summary={})

    start_dt = datetime.combine(date_from_obj, datetime.min.time())
    end_dt = datetime.combine(date_to_obj, datetime.max.time())

    # --- Section 1: Reels Currently In Production ---
    current_reels = Reel.query.filter_by(status=ReelStatus.IN_PRODUCTION).order_by(
        Reel.material_type_id, Reel.reel_id_number
    ).all()

    # --- Section 2: Production History (movements in date range) ---
    history = db.session.query(ReelMovement).filter(
        ReelMovement.movement_type.in_([
            MovementType.SENT_TO_PRODUCTION, MovementType.RETURNED_FROM_PRODUCTION, MovementType.CONSUMED
        ]),
        ReelMovement.timestamp >= start_dt,
        ReelMovement.timestamp <= end_dt
    ).order_by(
        ReelMovement.timestamp.desc()
    ).all()

    # --- Section 3: Summary stats ---
    sent_count = sum(1 for m in history if m.movement_type == MovementType.SENT_TO_PRODUCTION)
    returned_count = sum(1 for m in history if m.movement_type == MovementType.RETURNED_FROM_PRODUCTION)
    consumed_count = sum(1 for m in history if m.movement_type == MovementType.CONSUMED)
    total_weight_used = sum(m.weight_used for m in history
                           if m.movement_type in (MovementType.RETURNED_FROM_PRODUCTION, MovementType.CONSUMED))

    summary = {
        'sent': sent_count,
        'returned': returned_count,
        'consumed': consumed_count,
        'weight_used': total_weight_used,
        'currently_in_production': len(current_reels),
        'current_weight': sum(r.current_weight for r in current_reels),
    }

    return render_template('production_report.html',
                         date_from=date_from,
                         date_to=date_to,
                         current_reels=current_reels,
                         history=history,
                         summary=summary)


# ============================================================================
# STOCK PIVOT DATA HELPER
# ============================================================================

def _build_stock_pivot_data(reel_width_filter, grade_id_filter, vendor_id_filter, month_filter):
    """Build pivot table data for the stock report. Used by HTML, Excel and PDF exports."""
    import calendar as _calendar

    def _apply_filters(q, rwf, gf, vf):
        if rwf:
            q = q.filter(Reel.reel_width == float(rwf))
        if gf:
            q = q.filter(Reel.grade_id == int(gf))
        if vf:
            q = q.filter(Reel.vendor_id == int(vf))
        return q

    def _query_stock_at(cutoff_dt):
        max_mov = db.session.query(
            ReelMovement.reel_id,
            func.max(ReelMovement.id).label('max_id')
        ).filter(ReelMovement.timestamp <= cutoff_dt
        ).group_by(ReelMovement.reel_id).subquery()

        q = db.session.query(
            MaterialType.name.label('material_type'),
            GSMGrade.gsm_value.label('gsm'),
            Vendor.name.label('vendor_name'),
            Reel.reel_width,
            func.sum(ReelMovement.weight_after).label('total_weight')
        ).select_from(ReelMovement).join(
            max_mov,
            (ReelMovement.reel_id == max_mov.c.reel_id) &
            (ReelMovement.id == max_mov.c.max_id)
        ).join(Reel, ReelMovement.reel_id == Reel.id
        ).join(Vendor, Reel.vendor_id == Vendor.id
        ).join(MaterialType, Reel.material_type_id == MaterialType.id
        ).join(GSMGrade, Reel.grade_id == GSMGrade.id
        ).filter(ReelMovement.movement_type.in_(
            [MovementType.RECEIVED, MovementType.RETURNED_FROM_PRODUCTION, MovementType.SENT_TO_PRODUCTION]))
        q = _apply_filters(q, reel_width_filter, grade_id_filter, vendor_id_filter)
        return q.group_by(
            MaterialType.name, GSMGrade.gsm_value, Vendor.name, Reel.reel_width
        ).all()

    report_date_label = datetime.now()
    if month_filter:
        year, month = map(int, month_filter.split('-'))
        last_day = _calendar.monthrange(year, month)[1]
        cutoff = datetime(year, month, last_day, 23, 59, 59)
        report_date_label = cutoff
        rows = _query_stock_at(cutoff)
    else:
        query = db.session.query(
            MaterialType.name.label('material_type'),
            GSMGrade.gsm_value.label('gsm'),
            Vendor.name.label('vendor_name'),
            Reel.reel_width,
            func.sum(Reel.current_weight).label('total_weight')
        ).join(Vendor, Reel.vendor_id == Vendor.id
        ).join(MaterialType, Reel.material_type_id == MaterialType.id
        ).join(GSMGrade, Reel.grade_id == GSMGrade.id
        ).filter(Reel.status == ReelStatus.IN_INVENTORY)
        query = _apply_filters(query, reel_width_filter, grade_id_filter, vendor_id_filter)
        rows = query.group_by(
            MaterialType.name, GSMGrade.gsm_value, Vendor.name, Reel.reel_width
        ).all()

    pivot = {}
    col_set = set()
    width_set = set()
    for r in rows:
        w = int(r.reel_width)
        ck = f"{r.material_type}|{int(r.gsm)}|{r.vendor_name}"
        if w not in pivot:
            pivot[w] = {}
        pivot[w][ck] = float(r.total_weight or 0)
        col_set.add((r.material_type, int(r.gsm), r.vendor_name))
        width_set.add(w)

    columns = sorted(col_set, key=lambda c: (c[0], c[1], c[2]))
    col_keys = [f"{c[0]}|{c[1]}|{c[2]}" for c in columns]

    material_groups = []
    if columns:
        current_mat = columns[0][0]
        start = 0
        for i, col in enumerate(columns):
            if col[0] != current_mat:
                material_groups.append({'name': current_mat, 'start': start, 'span': i - start})
                current_mat = col[0]
                start = i
        material_groups.append({'name': current_mat, 'start': start, 'span': len(columns) - start})

    reel_widths_in_data = sorted(width_set)
    row_totals = {w: sum(pivot.get(w, {}).values()) for w in reel_widths_in_data}
    col_totals = {ck: sum(pivot.get(w, {}).get(ck, 0) for w in reel_widths_in_data) for ck in col_keys}
    grand_total = sum(row_totals.values())

    total_reels = Reel.query.filter_by(status=ReelStatus.IN_INVENTORY).count()

    return dict(
        columns=columns, col_keys=col_keys, material_groups=material_groups,
        reel_widths_in_data=reel_widths_in_data, pivot=pivot,
        row_totals=row_totals, col_totals=col_totals, grand_total=grand_total,
        total_reels=total_reels, report_date_label=report_date_label
    )


# ============================================================================
# OVERALL STOCK REPORT
# ============================================================================

@app.route('/reports/stock', methods=['GET', 'POST'])
@login_required
def overall_stock_report():
    """Overall stock report in pivot-table format matching the daily stock sheet."""
    import calendar

    reel_width_filter = request.form.get('reel_width') or request.args.get('reel_width') or ''
    grade_id_filter = request.form.get('grade_id') or request.args.get('grade_id') or ''
    vendor_id_filter = request.form.get('vendor_id') or request.args.get('vendor_id') or ''
    month_filter = request.form.get('report_month') or request.args.get('report_month') or ''

    # Operator Restriction: Operators cannot use filters
    if session.get('role') == 'operator':
        reel_width_filter = ''
        grade_id_filter = ''
        vendor_id_filter = ''
        month_filter = ''

    def _apply_filters(q, rwf, gf, vf):
        if rwf:
            q = q.filter(Reel.reel_width == float(rwf))
        if gf:
            q = q.filter(Reel.grade_id == int(gf))
        if vf:
            q = q.filter(Reel.vendor_id == int(vf))
        return q

    def _query_stock_at(cutoff_dt):
        """Get stock data as of a cutoff datetime using movement history."""
        max_mov = db.session.query(
            ReelMovement.reel_id,
            func.max(ReelMovement.id).label('max_id')
        ).filter(
            ReelMovement.timestamp <= cutoff_dt
        ).group_by(ReelMovement.reel_id).subquery()

        q = db.session.query(
            MaterialType.name.label('material_type'),
            GSMGrade.gsm_value.label('gsm'),
            Vendor.name.label('vendor_name'),
            Reel.reel_width,
            func.sum(ReelMovement.weight_after).label('total_weight')
        ).select_from(ReelMovement).join(
            max_mov,
            (ReelMovement.reel_id == max_mov.c.reel_id) &
            (ReelMovement.id == max_mov.c.max_id)
        ).join(Reel, ReelMovement.reel_id == Reel.id
        ).join(Vendor, Reel.vendor_id == Vendor.id
        ).join(MaterialType, Reel.material_type_id == MaterialType.id
        ).join(GSMGrade, Reel.grade_id == GSMGrade.id
        ).filter(
            ReelMovement.movement_type.in_([MovementType.RECEIVED, MovementType.RETURNED_FROM_PRODUCTION, MovementType.SENT_TO_PRODUCTION])
        )
        q = _apply_filters(q, reel_width_filter, grade_id_filter, vendor_id_filter)
        return q.group_by(
            MaterialType.name, GSMGrade.gsm_value, Vendor.name, Reel.reel_width
        ).all()

    def _build_pivot(rows):
        """Build pivot dict from query rows."""
        p = {}
        for r in rows:
            w = int(r.reel_width)
            ck = f"{r.material_type}|{int(r.gsm)}|{r.vendor_name}"
            if w not in p:
                p[w] = {}
            p[w][ck] = float(r.total_weight or 0)
        return p

    # --- Determine data source based on month filter ---
    prev_rows = None
    report_date_label = datetime.now()

    if month_filter:
        year, month = map(int, month_filter.split('-'))
        last_day = calendar.monthrange(year, month)[1]
        month_end_dt = datetime(year, month, last_day, 23, 59, 59)
        report_date_label = month_end_dt

        rows = _query_stock_at(month_end_dt)

        # Previous month for comparison
        if month == 1:
            py, pm = year - 1, 12
        else:
            py, pm = year, month - 1
        prev_last_day = calendar.monthrange(py, pm)[1]
        prev_month_end_dt = datetime(py, pm, prev_last_day, 23, 59, 59)
        prev_rows = _query_stock_at(prev_month_end_dt)
    else:
        # Live current inventory
        query = db.session.query(
            MaterialType.name.label('material_type'),
            GSMGrade.gsm_value.label('gsm'),
            Vendor.name.label('vendor_name'),
            Reel.reel_width,
            func.sum(Reel.current_weight).label('total_weight')
        ).join(Vendor, Reel.vendor_id == Vendor.id
        ).join(MaterialType, Reel.material_type_id == MaterialType.id
        ).join(GSMGrade, Reel.grade_id == GSMGrade.id
        ).filter(Reel.status == ReelStatus.IN_INVENTORY)
        query = _apply_filters(query, reel_width_filter, grade_id_filter, vendor_id_filter)
        rows = query.group_by(
            MaterialType.name, GSMGrade.gsm_value, Vendor.name, Reel.reel_width
        ).all()

    # Build pivot table from rows
    pivot = _build_pivot(rows)

    # Build column structure
    col_set = set()
    width_set = set()
    for r in rows:
        col_set.add((r.material_type, int(r.gsm), r.vendor_name))
        width_set.add(int(r.reel_width))

    columns = sorted(col_set, key=lambda c: (c[0], c[1], c[2]))
    col_keys = [f"{c[0]}|{c[1]}|{c[2]}" for c in columns]

    # Material type grouping for merged headers
    material_groups = []
    if columns:
        current_mat = columns[0][0]
        start = 0
        for i, col in enumerate(columns):
            if col[0] != current_mat:
                material_groups.append({'name': current_mat, 'start': start, 'span': i - start})
                current_mat = col[0]
                start = i
        material_groups.append({'name': current_mat, 'start': start, 'span': len(columns) - start})

    reel_widths_in_data = sorted(width_set)

    # Calculate totals
    row_totals = {w: sum(pivot.get(w, {}).values()) for w in reel_widths_in_data}
    col_totals = {ck: sum(pivot.get(w, {}).get(ck, 0) for w in reel_widths_in_data) for ck in col_keys}
    grand_total = sum(row_totals.values())

    # Previous month comparison
    prev_pivot = _build_pivot(prev_rows) if prev_rows else {}
    prev_row_totals = {w: sum(prev_pivot.get(w, {}).values()) for w in reel_widths_in_data} if prev_rows else {}
    prev_col_totals = {ck: sum(prev_pivot.get(w, {}).get(ck, 0) for w in reel_widths_in_data) for ck in col_keys} if prev_rows else {}
    prev_grand_total = sum(prev_row_totals.values()) if prev_rows else 0

    # Diff calculation for change highlighting
    diff = {}
    if prev_rows:
        for w in reel_widths_in_data:
            diff[w] = {}
            for ck in col_keys:
                curr_val = pivot.get(w, {}).get(ck, 0)
                prev_val = prev_pivot.get(w, {}).get(ck, 0)
                if curr_val != prev_val:
                    diff[w][ck] = curr_val - prev_val

    # Count reels in inventory
    reel_count_q = Reel.query.filter_by(status=ReelStatus.IN_INVENTORY)
    reel_count_q = _apply_filters(reel_count_q, reel_width_filter, grade_id_filter, vendor_id_filter)
    total_reels = reel_count_q.count()

    # Dropdown data for filters
    grades = GSMGrade.query.filter_by(is_active=True).order_by(GSMGrade.gsm_value).all()
    vendors_list = Vendor.query.filter_by(is_active=True).order_by(Vendor.name).all()

    return render_template('overall_stock_report.html',
                         now=report_date_label,
                         month_filter=month_filter,
                         reel_width_filter=reel_width_filter,
                         grade_id_filter=grade_id_filter,
                         vendor_id_filter=vendor_id_filter,
                         reel_widths=REEL_WIDTHS,
                         grades=grades,
                         vendors=vendors_list,
                         total_reels=total_reels,
                         grand_total=grand_total,
                         prev_grand_total=prev_grand_total,
                         material_groups=material_groups,
                         columns=columns,
                         col_keys=col_keys,
                         reel_widths_in_data=reel_widths_in_data,
                         pivot=pivot,
                         diff=diff,
                         row_totals=row_totals,
                         prev_row_totals=prev_row_totals,
                         col_totals=col_totals,
                         prev_col_totals=prev_col_totals)

# ============================================================================
# EXCEL TEMPLATE DOWNLOAD & UPLOAD
# ============================================================================

@app.route('/reels/download-template')
@role_required('admin', 'manager', 'operator')
def download_excel_template():
    """Download Excel template for bulk inventory upload"""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from io import BytesIO
        from flask import send_file

        wb = openpyxl.Workbook()

        # Sheet 1: Inventory Data
        ws = wb.active
        ws.title = "Inventory Data"

        headers = [
            'Vendor',
            'Invoice Number',
            'Invoice Date (DD-MM-YYYY)',
            'Date Received (DD-MM-YYYY)',
            'Paper Type',
            'Paper Grade (GSM)',
            'Reel ID Number',
            'Paper Size / Reel Width (mm)',
            'Reel Weight (kg)',
            'To Client/Production'
        ]

        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="0066CC", end_color="0066CC", fill_type="solid")
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center', wrap_text=True)
            cell.border = thin_border

        # Set column widths
        widths = [20, 20, 22, 22, 20, 18, 20, 24, 18, 25]
        for col, width in enumerate(widths, 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = width

        # Sheet 2: Instructions & Reference
        ref_ws = wb.create_sheet("Instructions")

        vendors = Vendor.query.filter_by(is_active=True).order_by(Vendor.name).all()
        material_types = MaterialType.query.filter_by(is_active=True).order_by(MaterialType.name).all()
        grades = GSMGrade.query.filter_by(is_active=True).order_by(GSMGrade.gsm_value).all()

        # Title
        title_font = Font(bold=True, size=14, color="0066CC")
        section_font = Font(bold=True, size=11)
        note_font = Font(italic=True, color="666666")

        ref_ws.cell(row=1, column=1, value="Quickpack Inventory - Bulk Upload Instructions").font = title_font
        ref_ws.merge_cells('A1:D1')

        # Instructions section
        ref_ws.cell(row=3, column=1, value="How to Use:").font = section_font
        instructions = [
            "1. Fill in the 'Inventory Data' sheet with your reel information.",
            "2. All dates must be in DD-MM-YYYY format (e.g. 25-01-2026).",
            "3. Paper Type must match one of the types listed below exactly.",
            "4. Paper Grade must be a valid GSM value listed below.",
            "5. Paper Size / Reel Size must be in millimeters.",
            "6. Paper Weight must be in kilograms (kg).",
            "7. Vendor, Paper Type, Reel Weight are required fields.",
            "8. Reel ID Number must be unique. If left blank, it will be auto-generated.",
        ]
        for i, text in enumerate(instructions):
            ref_ws.cell(row=4 + i, column=1, value=text)

        # Paper Types section
        paper_row = 4 + len(instructions) + 1
        ref_ws.cell(row=paper_row, column=1, value="Available Paper Types:").font = section_font
        pt_header_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
        ref_ws.cell(row=paper_row + 1, column=1, value="Paper Type").font = Font(bold=True)
        ref_ws.cell(row=paper_row + 1, column=1).fill = pt_header_fill
        ref_ws.cell(row=paper_row + 1, column=2, value="Description").font = Font(bold=True)
        ref_ws.cell(row=paper_row + 1, column=2).fill = pt_header_fill
        for i, mt in enumerate(material_types):
            ref_ws.cell(row=paper_row + 2 + i, column=1, value=mt.name)
            ref_ws.cell(row=paper_row + 2 + i, column=2, value=mt.description or '')

        # GSM Values section
        gsm_row = paper_row + 2 + len(material_types) + 1
        ref_ws.cell(row=gsm_row, column=1, value="Available GSM Grades:").font = section_font
        ref_ws.cell(row=gsm_row + 1, column=1, value="GSM Value").font = Font(bold=True)
        ref_ws.cell(row=gsm_row + 1, column=1).fill = pt_header_fill
        for i, g in enumerate(grades):
            ref_ws.cell(row=gsm_row + 2 + i, column=1, value=int(g.gsm_value))

        # Reel Widths section
        rw_row = gsm_row + 2 + len(grades) + 1
        ref_ws.cell(row=rw_row, column=1, value="Available Reel Sizes (mm):").font = section_font
        ref_ws.cell(row=rw_row + 1, column=1, value="Size (mm)").font = Font(bold=True)
        ref_ws.cell(row=rw_row + 1, column=1).fill = pt_header_fill
        for i, w in enumerate(REEL_WIDTHS):
            ref_ws.cell(row=rw_row + 2 + i, column=1, value=w)

        # Vendors section
        ven_row = rw_row + 2 + len(REEL_WIDTHS) + 1
        ref_ws.cell(row=ven_row, column=1, value="Registered Vendors:").font = section_font
        ref_ws.cell(row=ven_row + 1, column=1, value="Vendor Name").font = Font(bold=True)
        ref_ws.cell(row=ven_row + 1, column=1).fill = pt_header_fill
        for i, v in enumerate(vendors):
            ref_ws.cell(row=ven_row + 2 + i, column=1, value=v.name)

        ref_ws.column_dimensions['A'].width = 45
        ref_ws.column_dimensions['B'].width = 35

        output = BytesIO()
        wb.save(output)
        output.seek(0)

        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='quickpack_inventory_template.xlsx'
        )

    except ImportError:
        flash('Excel support requires openpyxl. Install it with: pip install openpyxl', 'danger')
        return redirect(url_for('add_reel'))


@app.route('/reels/upload', methods=['GET', 'POST'])
@role_required('admin', 'manager', 'operator')
def upload_excel_inventory():
    """Upload Excel file to bulk-add reels to inventory.
    Supports two formats:
      1. Flat format: Paper Type, GSM, Vendor, Reel Width, Reel ID, Weight, Date, Notes
      2. Stock sheet format: Material types in row 2 (merged), GSM in row 3,
         Vendors in row 4, reel widths in column A, weights in body cells
    """
    if request.method == 'POST':
        try:
            import openpyxl

            file = request.files.get('excel_file')
            if not file or not file.filename.endswith(('.xlsx', '.xls')):
                flash('Please upload a valid Excel file (.xlsx).', 'danger')
                return redirect(url_for('upload_excel_inventory'))

            wb = openpyxl.load_workbook(file)
            ws = wb.active

            # Parse optional date range for stock sheet uploads
            import random as _random
            date_from_str = request.form.get('date_from', '').strip()
            date_to_str = request.form.get('date_to', '').strip()
            date_range = None
            if date_from_str and date_to_str:
                try:
                    d_from = datetime.strptime(date_from_str, '%Y-%m-%d').date()
                    d_to = datetime.strptime(date_to_str, '%Y-%m-%d').date()
                    if d_from <= d_to:
                        total_days = (d_to - d_from).days
                        date_range = (d_from, d_to, total_days)
                except ValueError:
                    pass

            # Build lookup maps
            vendor_map = {v.name.lower(): v.id for v in Vendor.query.filter_by(is_active=True).all()}
            material_type_map = {mt.name.lower(): mt.id for mt in MaterialType.query.filter_by(is_active=True).all()}
            grade_map = {int(g.gsm_value): g.id for g in GSMGrade.query.filter_by(is_active=True).all()}

            auto_created = []  # track auto-created master records

            def _get_or_create_vendor(name):
                key = name.lower()
                if key not in vendor_map:
                    v = Vendor(name=name)
                    db.session.add(v)
                    db.session.flush()
                    vendor_map[key] = v.id
                    auto_created.append(f"Vendor '{name}'")
                return vendor_map[key]

            def _get_or_create_material_type(name):
                key = name.lower()
                if key not in material_type_map:
                    mt = MaterialType(name=name)
                    db.session.add(mt)
                    db.session.flush()
                    material_type_map[key] = mt.id
                    auto_created.append(f"Paper Type '{name}'")
                return material_type_map[key]

            def _get_or_create_gsm(gsm_int):
                if gsm_int not in grade_map:
                    g = GSMGrade(name=f'{gsm_int} GSM', gsm_value=gsm_int)
                    db.session.add(g)
                    db.session.flush()
                    grade_map[gsm_int] = g.id
                    auto_created.append(f"GSM '{gsm_int}'")
                return grade_map[gsm_int]

            # --- Detect format ---
            # Check cell A1 for stock sheet title or flat header
            cell_a1 = str(ws.cell(row=1, column=1).value or '').strip().lower()
            is_stock_sheet = 'quickpack' in cell_a1 or 'stock' in cell_a1 or 'daily' in cell_a1

            # Also detect if row 3 has numeric GSM values across many columns (stock sheet)
            if not is_stock_sheet:
                gsm_count = 0
                for col in range(2, min(ws.max_column + 1, 20)):
                    val = ws.cell(row=3, column=col).value
                    if val and isinstance(val, (int, float)) and 50 < val < 500:
                        gsm_count += 1
                if gsm_count >= 3:
                    is_stock_sheet = True

            def _parse_date_ddmmyyyy(val):
                """Parse date from DD-MM-YYYY string, datetime object, or date object."""
                if val is None:
                    return None
                if isinstance(val, datetime):
                    return val.date()
                if hasattr(val, 'year') and hasattr(val, 'month') and hasattr(val, 'day'):
                    return val
                if isinstance(val, str) and val.strip():
                    val = val.strip()
                    for fmt in ('%d-%m-%Y', '%d/%m/%Y', '%Y-%m-%d', '%d-%m-%y', '%d/%m/%y'):
                        try:
                            return datetime.strptime(val, fmt).date()
                        except ValueError:
                            pass
                return None

            success_count = 0
            updated_count = 0
            error_rows = []
            upload_status = ReelStatus.PENDING_APPROVAL if session.get('role') == 'operator' else ReelStatus.IN_INVENTORY

            if is_stock_sheet:
                # --- STOCK SHEET FORMAT ---
                # Row 2: Material type headers (merged cells)
                # Row 3: GSM values
                # Row 4: Vendor names
                # Row 5+: Reel width in col A, weight values in body
                # Last row with "TOTAL" in col A is skipped

                # Resolve merged cells for material type row
                # Build a map: column_number -> material_type_name
                col_material = {}
                col_gsm = {}
                col_vendor = {}

                # Handle merged cells - find which material type each column belongs to
                merged_ranges = list(ws.merged_cells.ranges)
                for mr in merged_ranges:
                    if mr.min_row == 2 and mr.max_row == 2:
                        val = ws.cell(row=2, column=mr.min_col).value
                        if val:
                            for c in range(mr.min_col, mr.max_col + 1):
                                col_material[c] = str(val).strip()

                # Also check unmerged cells in row 2
                for col in range(2, ws.max_column + 1):
                    if col not in col_material:
                        val = ws.cell(row=2, column=col).value
                        if val and str(val).strip().upper() != 'TOTAL':
                            col_material[col] = str(val).strip()

                # Read GSM from row 3 and Vendor from row 4
                for col in range(2, ws.max_column + 1):
                    gsm_val = ws.cell(row=3, column=col).value
                    vendor_val = ws.cell(row=4, column=col).value
                    if gsm_val is not None:
                        try:
                            col_gsm[col] = int(float(gsm_val))
                        except (ValueError, TypeError):
                            pass
                    if vendor_val is not None:
                        col_vendor[col] = str(vendor_val).strip()

                # Find valid data columns (must have all three: material, gsm, vendor)
                valid_cols = [c for c in col_material if c in col_gsm and c in col_vendor]

                if not valid_cols:
                    flash('Could not detect stock sheet columns. Ensure row 2 has Material Types, row 3 has GSM values, and row 4 has Vendor names.', 'danger')
                    return redirect(url_for('upload_excel_inventory'))

                # Generate auto-increment reel IDs
                # Find the highest existing BULK- ID
                existing_bulk = db.session.query(Reel.reel_id_number).filter(
                    Reel.reel_id_number.like('BULK-%')
                ).all()
                max_bulk = 0
                for (rid,) in existing_bulk:
                    try:
                        num = int(rid.replace('BULK-', ''))
                        max_bulk = max(max_bulk, num)
                    except ValueError:
                        pass
                next_id = max_bulk + 1

                today = _utcnow().date()

                # If no date range given, scan rows 1–2 of the sheet for an embedded date
                sheet_date = None
                if not date_range:
                    for scan_row in range(1, 3):
                        for scan_col in range(1, ws.max_column + 1):
                            parsed = _parse_date_ddmmyyyy(ws.cell(row=scan_row, column=scan_col).value)
                            if parsed:
                                sheet_date = parsed
                                break
                        if sheet_date:
                            break

                def _pick_date():
                    """Pick date from form range, sheet header, or today."""
                    if date_range:
                        d_from, d_to, total_days = date_range
                        return d_from + timedelta(days=_random.randint(0, total_days))
                    if sheet_date:
                        return sheet_date
                    return today

                # Process data rows (row 5 onwards)
                for row_num in range(5, ws.max_row + 1):
                    reel_width_val = ws.cell(row=row_num, column=1).value
                    if reel_width_val is None:
                        continue
                    if str(reel_width_val).strip().upper() == 'TOTAL':
                        break  # Stop at TOTAL row

                    try:
                        reel_width = float(reel_width_val)
                    except (ValueError, TypeError):
                        continue

                    for col in valid_cols:
                        weight_val = ws.cell(row=row_num, column=col).value
                        if weight_val is None or weight_val == 0 or weight_val == '':
                            continue

                        try:
                            reel_weight = float(weight_val)
                            if reel_weight <= 0:
                                continue

                            mat_name = col_material[col]
                            gsm_int = col_gsm[col]
                            ven_name = col_vendor[col]

                            mt_id = _get_or_create_material_type(mat_name)
                            g_id = _get_or_create_gsm(gsm_int)
                            v_id = _get_or_create_vendor(ven_name)

                            reel_id = f"BULK-{next_id:05d}"
                            next_id += 1

                            reel = Reel(
                                reel_id_number=reel_id,
                                vendor_id=v_id,
                                material_type_id=mt_id,
                                grade_id=g_id,
                                reel_width=reel_width,
                                initial_weight=reel_weight,
                                current_weight=reel_weight,
                                status=upload_status,
                                date_received=_pick_date(),
                                received_by=session['user_id'],
                                notes='Stock sheet upload'
                            )
                            db.session.add(reel)
                            db.session.flush()

                            movement = ReelMovement(
                                reel_id=reel.id,
                                movement_type=MovementType.RECEIVED,
                                weight_before=0,
                                weight_after=reel_weight,
                                weight_used=0,
                                performed_by=session['user_id'],
                                timestamp=datetime.combine(reel.date_received, datetime.min.time().replace(hour=8)),
                                notes='Stock sheet upload'
                            )
                            db.session.add(movement)
                            success_count += 1

                        except Exception as e:
                            error_rows.append(f"Row {row_num}, Col {col}: {str(e)}")

            else:
                # --- FLAT FORMAT ---
                # Columns: Vendor, Invoice Number, Invoice Date, Date Received, Paper Type,
                #          Paper Grade (GSM), Reel ID Number, Paper Size/Reel Width (mm), Reel Weight (kg), To Client/Production

                # Generate auto-increment reel IDs
                existing_bulk = db.session.query(Reel.reel_id_number).filter(
                    Reel.reel_id_number.like('BULK-%')
                ).all()
                max_bulk = 0
                for (rid,) in existing_bulk:
                    try:
                        num = int(rid.replace('BULK-', ''))
                        max_bulk = max(max_bulk, num)
                    except ValueError:
                        pass
                next_id = max_bulk + 1

                date_defaulted_count = 0
                for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                    if not row or not any(row):
                        continue

                    try:
                        vendor_name = str(row[0]).strip() if row[0] else ''
                        invoice_num = str(row[1]).strip() if len(row) > 1 and row[1] else None
                        invoice_date_val = row[2] if len(row) > 2 else None
                        date_val = row[3] if len(row) > 3 else None
                        material_type_name = str(row[4]).strip() if len(row) > 4 and row[4] else ''
                        gsm_val = row[5] if len(row) > 5 else None
                        reel_id_val = str(row[6]).strip() if len(row) > 6 and row[6] else ''
                        reel_width_val = row[7] if len(row) > 7 else None
                        weight_val = row[8] if len(row) > 8 else None
                        notes_val = str(row[9]).strip() if len(row) > 9 and row[9] else ''

                        if not all([vendor_name, material_type_name, weight_val]):
                            error_rows.append(f"Row {row_num}: Missing required fields (Vendor, Paper Type, Reel Weight)")
                            continue

                        # Parse date received — fallback to invoice date, then today
                        date_received = _parse_date_ddmmyyyy(date_val)
                        if date_received is None:
                            date_received = _parse_date_ddmmyyyy(invoice_date_val)
                        if date_received is None:
                            date_received = _utcnow().date()
                            date_defaulted_count += 1

                        # Parse invoice date
                        parsed_invoice_date = _parse_date_ddmmyyyy(invoice_date_val)

                        v_id = _get_or_create_vendor(vendor_name)
                        mt_id = _get_or_create_material_type(material_type_name)

                        if gsm_val:
                            gsm_int = int(float(gsm_val))
                            g_id = _get_or_create_gsm(gsm_int)
                        else:
                            error_rows.append(f"Row {row_num}: Missing Paper Grade (GSM)")
                            continue

                        if reel_width_val:
                            reel_width = float(reel_width_val)
                        else:
                            error_rows.append(f"Row {row_num}: Missing Paper Size / Reel Size")
                            continue

                        reel_weight = float(weight_val)

                        if reel_weight <= 0:
                            error_rows.append(f"Row {row_num}: Weight must be > 0")
                            continue

                        # Use provided Reel ID or auto-generate
                        if reel_id_val:
                            existing_reel = Reel.query.filter_by(reel_id_number=reel_id_val).first()
                            if existing_reel:
                                # UPDATE path — overwrite descriptor fields
                                existing_reel.vendor_id = v_id
                                existing_reel.material_type_id = mt_id
                                existing_reel.grade_id = g_id
                                existing_reel.reel_width = reel_width
                                existing_reel.invoice_number = invoice_num
                                existing_reel.invoice_date = parsed_invoice_date
                                existing_reel.date_received = date_received
                                existing_reel.notes = notes_val
                                # Reset both weights only if reel hasn't been used in production
                                if existing_reel.current_weight == existing_reel.initial_weight:
                                    existing_reel.initial_weight = reel_weight
                                    existing_reel.current_weight = reel_weight
                                else:
                                    existing_reel.initial_weight = reel_weight
                                    # current_weight left unchanged — reel is partially used
                                db.session.flush()
                                log_audit('UPDATE', 'reel', record_id=existing_reel.id,
                                          description=f'Reel {reel_id_val} updated via bulk upload')
                                updated_count += 1
                                continue
                            reel_id = reel_id_val
                        else:
                            reel_id = f"BULK-{next_id:05d}"
                            next_id += 1

                        reel = Reel(
                            reel_id_number=reel_id,
                            vendor_id=v_id,
                            material_type_id=mt_id,
                            grade_id=g_id,
                            reel_width=reel_width,
                            initial_weight=reel_weight,
                            current_weight=reel_weight,
                            status=upload_status,
                            date_received=date_received,
                            received_by=session['user_id'],
                            notes=notes_val,
                            invoice_number=invoice_num,
                            invoice_date=parsed_invoice_date
                        )
                        db.session.add(reel)
                        db.session.flush()

                        movement = ReelMovement(
                            reel_id=reel.id,
                            movement_type=MovementType.RECEIVED,
                            weight_before=0,
                            weight_after=reel_weight,
                            weight_used=0,
                            performed_by=session['user_id'],
                            timestamp=datetime.combine(date_received, datetime.min.time().replace(hour=8)),
                            notes='Bulk upload'
                        )
                        db.session.add(movement)
                        success_count += 1

                    except Exception as e:
                        error_rows.append(f"Row {row_num}: {str(e)}")

            db.session.commit()

            format_name = 'stock sheet' if is_stock_sheet else 'flat'
            if success_count > 0 or updated_count > 0:
                log_audit('CREATE', 'reel', description=f'Bulk uploaded {success_count} new, {updated_count} updated reels from Excel ({format_name} format)')
                parts = []
                if success_count:
                    parts.append(f'{success_count} new reels added')
                if updated_count:
                    parts.append(f'{updated_count} existing reels updated')
                flash(f'Upload complete: {", ".join(parts)}.', 'success')
            if auto_created:
                flash(f'Auto-created {len(auto_created)} new master record(s): {", ".join(auto_created)}', 'info')

            if date_defaulted_count > 0:
                flash(
                    f'{date_defaulted_count} row(s) had missing or unrecognised dates — '
                    f"today's date ({_utcnow().date()}) was used. "
                    f'These reels will not appear in historical month reports for earlier months.',
                    'warning'
                )

            if error_rows:
                error_msg = f'{len(error_rows)} cell(s) had errors: ' + '; '.join(error_rows[:5])
                if len(error_rows) > 5:
                    error_msg += f'... and {len(error_rows) - 5} more'
                flash(error_msg, 'warning')

            return redirect(url_for('reels'))

        except ImportError:
            flash('Excel support requires openpyxl. Install it with: pip install openpyxl', 'danger')
        except Exception as e:
            db.session.rollback()
            flash(f'Error processing file: {str(e)}', 'danger')

    return render_template('upload_inventory.html')


# ============================================================================
# DATABASE INITIALIZATION
# ============================================================================

def init_db():
    """Initialize database with default data"""
    with app.app_context():
        # Create all tables
        db.create_all()

        # Migrate: add new columns to existing tables if missing.
        # NOTE: db.create_all() creates missing TABLES but never adds columns to
        # existing ones. The production startup path (wsgi.py -> init_db) does not
        # run `flask db upgrade`, so any column added by a later Alembic migration
        # must also be patched in here, or every Reel query will fail with
        # "no such column" on databases created before that migration.
        import sqlalchemy
        inspector = sqlalchemy.inspect(db.engine)
        reel_columns = [col['name'] for col in inspector.get_columns('reel')]
        with db.engine.connect() as conn:
            if 'invoice_number' not in reel_columns:
                conn.execute(sqlalchemy.text('ALTER TABLE reel ADD COLUMN invoice_number VARCHAR(100)'))
                conn.commit()
            if 'invoice_date' not in reel_columns:
                conn.execute(sqlalchemy.text('ALTER TABLE reel ADD COLUMN invoice_date DATE'))
                conn.commit()
            # operator_edit_count is NOT NULL — SQLite requires a DEFAULT when adding it.
            if 'operator_edit_count' not in reel_columns:
                conn.execute(sqlalchemy.text(
                    'ALTER TABLE reel ADD COLUMN operator_edit_count INTEGER NOT NULL DEFAULT 0'))
                conn.commit()
            if 'rejection_reason' not in reel_columns:
                conn.execute(sqlalchemy.text('ALTER TABLE reel ADD COLUMN rejection_reason TEXT'))
                conn.commit()

        # Startup self-check (SYSTEM_ANALYSIS_REPORT.md §6.3): log the resolved DB
        # path and confirm the reel table carries every column the model expects.
        # This turns a silent "no such column" failure into a loud startup warning.
        db_path = db.engine.url.database
        print(f"\n[startup] Database: {db_path}")
        reel_columns = [col['name'] for col in inspector.get_columns('reel')]
        expected_reel_columns = {c.name for c in Reel.__table__.columns}
        missing = expected_reel_columns - set(reel_columns)
        if missing:
            print(f"[startup] WARNING: reel table is missing columns: {sorted(missing)}")
            print("[startup] Reel queries will fail. Run `flask db upgrade` or check init_db().")
        else:
            print(f"[startup] Schema OK — reel table has all {len(expected_reel_columns)} expected columns.")

        # Check if any admin user exists (by role, not username)
        admin = User.query.filter_by(role='admin').first()
        if not admin:
            # Create default admin user
            admin = User(
                username='admin',
                full_name='System Administrator',
                role='admin',
                email='admin@quickpack.com'
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()

            print("\n" + "="*60)
            print("Default admin user created!")
            print("="*60)
            print("Default admin login:")
            print("  Username: admin")
            print("  Password: admin123")
            print("="*60)
            print("\nPLEASE CHANGE THE ADMIN PASSWORD AFTER FIRST LOGIN!")
            print("="*60 + "\n")

        # Seed default data only if tables are empty
        if MaterialType.query.count() == 0:
            material_types_data = [
                {'name': 'Kraft Liner', 'description': 'Kraft Liner Board materials'},
                {'name': 'White Kraft', 'description': 'White Kraft materials'},
                {'name': 'Flutting', 'description': 'Flutting materials'},
                {'name': 'Test Liner', 'description': 'Test Liner materials'}
            ]
            for mt_data in material_types_data:
                db.session.add(MaterialType(**mt_data))

        if Vendor.query.count() == 0:
            vendors_data = [
                {'name': 'VLB', 'description': 'VLB Vendor'},
                {'name': 'VAREL', 'description': 'VAREL Vendor'},
                {'name': 'IP', 'description': 'IP Vendor'},
                {'name': 'KLB', 'description': 'KLB Vendor'},
                {'name': 'KORAB', 'description': 'KORAB Vendor'},
                {'name': 'PORTO', 'description': 'PORTO Vendor'},
                {'name': 'MON', 'description': 'MON Vendor'},
                {'name': 'EAPM', 'description': 'EAPM Vendor'},
                {'name': 'ML', 'description': 'ML Vendor'},
                {'name': 'S.W.T.L', 'description': 'S.W.T.L Vendor'},
                {'name': 'WKL', 'description': 'WKL Vendor'},
                {'name': 'W.T.T.L', 'description': 'W.T.T.L Vendor'},
                {'name': 'UG / EGY', 'description': 'UG / EGY Vendor'},
                {'name': 'R-2000', 'description': 'R-2000 Vendor'},
                {'name': 'SAICA C.W.T.L', 'description': 'SAICA C.W.T.L Vendor'},
                {'name': 'MONDI', 'description': 'MONDI Vendor'},
                {'name': 'JUJA', 'description': 'JUJA Vendor'},
                {'name': 'PPM', 'description': 'PPM Vendor'}
            ]
            for vendor_data in vendors_data:
                db.session.add(Vendor(**vendor_data))

        if Machine.query.count() == 0:
            machines_data = [
                {'name': 'Line 1', 'line_number': 'L1', 'capacity': 1000.0, 'description': 'Production Line 1'},
                {'name': 'Line 2', 'line_number': 'L2', 'capacity': 1200.0, 'description': 'Production Line 2'},
                {'name': 'Line 3', 'line_number': 'L3', 'capacity': 800.0, 'description': 'Production Line 3'}
            ]
            for mach_data in machines_data:
                db.session.add(Machine(**mach_data))

        if GSMGrade.query.count() == 0:
            gsm_values = [110, 115, 120, 125, 130, 135, 150, 160, 165, 175, 225]
            for gsm in gsm_values:
                db.session.add(GSMGrade(
                    name=f'{gsm} GSM',
                    gsm_value=float(gsm),
                    description=f'{gsm} GSM Grade'
                ))

        db.session.commit()


# ============================================================================
# ERROR HANDLERS
# ============================================================================

def _redirect_by_role():
    """Redirect user to their appropriate landing page based on role."""
    role = session.get('role')
    if role == 'admin':
        return redirect(url_for('dashboard'))
    elif role == 'manager':
        return redirect(url_for('approvals'))
    else:
        return redirect(url_for('add_reel'))


@app.errorhandler(404)
def not_found_error(error):
    if 'user_id' in session:
        flash('Page not found.', 'warning')
        return _redirect_by_role()
    return redirect(url_for('login'))


@app.errorhandler(500)
def internal_error(error):
    # Log the full traceback so the real cause is diagnosable. Without this the
    # handler silently redirects and a root cause (e.g. a missing DB column) looks
    # like "the feature just isn't there." See SYSTEM_ANALYSIS_REPORT.md §6.2.
    app.logger.exception('Unhandled 500 error on %s %s', request.method, request.path)
    db.session.rollback()
    flash('An internal error occurred. Please try again.', 'danger')
    if 'user_id' in session:
        return _redirect_by_role()
    return redirect(url_for('login'))


# ============================================================================
# EXPORT STOCK REPORT
# ============================================================================

@app.route('/reports/stock/export', methods=['POST'])
@login_required
def export_stock_report():
    """Export the overall stock report as an Excel file."""
    import openpyxl
    import calendar
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    from io import BytesIO

    reel_width_filter = request.form.get('reel_width', '')
    grade_id_filter = request.form.get('grade_id', '')
    vendor_id_filter = request.form.get('vendor_id', '')
    month_filter = request.form.get('report_month', '')

    def _apply_filters(q):
        if reel_width_filter:
            q = q.filter(Reel.reel_width == float(reel_width_filter))
        if grade_id_filter:
            q = q.filter(Reel.grade_id == int(grade_id_filter))
        if vendor_id_filter:
            q = q.filter(Reel.vendor_id == int(vendor_id_filter))
        return q

    if month_filter:
        yr, mo = map(int, month_filter.split('-'))
        last_day = calendar.monthrange(yr, mo)[1]
        month_end_dt = datetime(yr, mo, last_day, 23, 59, 59)

        # Use movement history to get stock at end of month (matches on-screen report)
        max_mov = db.session.query(
            ReelMovement.reel_id,
            func.max(ReelMovement.id).label('max_id')
        ).filter(
            ReelMovement.timestamp <= month_end_dt
        ).group_by(ReelMovement.reel_id).subquery()

        query = db.session.query(
            MaterialType.name.label('material_type'),
            GSMGrade.gsm_value.label('gsm'),
            Vendor.name.label('vendor_name'),
            Reel.reel_width,
            func.sum(ReelMovement.weight_after).label('total_weight')
        ).select_from(ReelMovement).join(
            max_mov,
            (ReelMovement.reel_id == max_mov.c.reel_id) &
            (ReelMovement.id == max_mov.c.max_id)
        ).join(Reel, ReelMovement.reel_id == Reel.id
        ).join(Vendor, Reel.vendor_id == Vendor.id
        ).join(MaterialType, Reel.material_type_id == MaterialType.id
        ).join(GSMGrade, Reel.grade_id == GSMGrade.id
        ).filter(
            ReelMovement.movement_type.in_([MovementType.RECEIVED, MovementType.RETURNED_FROM_PRODUCTION, MovementType.SENT_TO_PRODUCTION])
        )
        query = _apply_filters(query)
        rows = query.group_by(
            MaterialType.name, GSMGrade.gsm_value, Vendor.name, Reel.reel_width
        ).all()
    else:
        query = db.session.query(
            MaterialType.name.label('material_type'),
            GSMGrade.gsm_value.label('gsm'),
            Vendor.name.label('vendor_name'),
            Reel.reel_width,
            func.sum(Reel.current_weight).label('total_weight')
        ).join(MaterialType, Reel.material_type_id == MaterialType.id
        ).join(GSMGrade, Reel.grade_id == GSMGrade.id
        ).join(Vendor, Reel.vendor_id == Vendor.id
        ).filter(Reel.status == ReelStatus.IN_INVENTORY)
        query = _apply_filters(query)
        rows = query.group_by(
            MaterialType.name, GSMGrade.gsm_value, Vendor.name, Reel.reel_width
        ).all()

    # Build pivot structures
    col_set = set()
    width_set = set()
    for r in rows:
        col_set.add((r.material_type, int(r.gsm), r.vendor_name))
        width_set.add(int(r.reel_width))

    columns = sorted(col_set, key=lambda c: (c[0], c[1], c[2]))
    col_keys = [f"{c[0]}|{c[1]}|{c[2]}" for c in columns]

    material_groups = []
    if columns:
        current_mat = columns[0][0]
        start = 0
        for i, col in enumerate(columns):
            if col[0] != current_mat:
                material_groups.append({'name': current_mat, 'start': start, 'span': i - start})
                current_mat = col[0]
                start = i
        material_groups.append({'name': current_mat, 'start': start, 'span': len(columns) - start})

    reel_widths_in_data = sorted(width_set)

    pivot = {}
    for r in rows:
        w = int(r.reel_width)
        ck = f"{r.material_type}|{int(r.gsm)}|{r.vendor_name}"
        if w not in pivot:
            pivot[w] = {}
        pivot[w][ck] = r.total_weight

    row_totals = {w: sum(pivot.get(w, {}).values()) for w in reel_widths_in_data}
    col_totals = {ck: sum(pivot.get(w, {}).get(ck, 0) for w in reel_widths_in_data) for ck in col_keys}
    grand_total = sum(row_totals.values())

    material_color_map = {
        'B Test Liner': '7B2D8E', 'Brown Kraft': '8B4513', 'Flower Kraft': 'CC5599',
        'Flutting': 'B8860B', 'Kore Kraft': '2E8B57', 'Kraft Liner': '2E5090',
        'Nyati Kraft': '4682B4', 'Test Liner': 'A0522D', 'White Kraft': '6B8E23',
        'WTTL': '556B2F',
    }

    # Create Excel workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Stock Report"

    # Styles
    title_font = Font(bold=True, size=14)
    subtitle_font = Font(size=10, italic=True)
    mat_font = Font(bold=True, size=10, color="FFFFFF")
    gsm_font = Font(bold=True, size=9)
    vendor_font = Font(bold=True, size=8)
    width_font = Font(bold=True, size=9)
    data_font = Font(size=9)
    total_font = Font(bold=True, size=10, color="FFFFFF")

    gsm_fill = PatternFill(start_color="D9E2F3", end_color="D9E2F3", fill_type="solid")
    vendor_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    width_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
    total_fill = PatternFill(start_color="333333", end_color="333333", fill_type="solid")

    center = Alignment(horizontal='center', vertical='center')
    right_align = Alignment(horizontal='right', vertical='center')
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )

    # Layout constants
    TITLE_ROW = 1
    MAT_ROW = 3
    GSM_ROW = 4
    VENDOR_ROW = 5
    DATA_START = 6
    COL_START = 2

    # Title
    now = datetime.now()
    ws.cell(row=TITLE_ROW, column=1, value="QUICKPACK LIMITED - OVERALL STOCK REPORT").font = title_font
    ws.merge_cells(start_row=TITLE_ROW, start_column=1, end_row=TITLE_ROW, end_column=8)

    ws.cell(row=TITLE_ROW + 1, column=1, value=now.strftime("As at %d %B %Y")).font = subtitle_font

    # Corner labels
    gsm_corner = ws.cell(row=GSM_ROW, column=1, value="GSM")
    gsm_corner.font = gsm_font; gsm_corner.fill = gsm_fill; gsm_corner.alignment = center; gsm_corner.border = thin_border
    v_corner = ws.cell(row=VENDOR_ROW, column=1, value="Vendor")
    v_corner.font = vendor_font; v_corner.fill = vendor_fill; v_corner.alignment = center; v_corner.border = thin_border

    # Material type merged headers
    for mg in material_groups:
        start_col = COL_START + mg['start']
        end_col = start_col + mg['span'] - 1
        color = material_color_map.get(mg['name'], '555555')
        fill = PatternFill(start_color=color, end_color=color, fill_type="solid")

        if start_col < end_col:
            ws.merge_cells(start_row=MAT_ROW, start_column=start_col,
                           end_row=MAT_ROW, end_column=end_col)

        cell = ws.cell(row=MAT_ROW, column=start_col, value=mg['name'].upper())
        cell.font = mat_font; cell.fill = fill; cell.alignment = center; cell.border = thin_border
        for c in range(start_col, end_col + 1):
            ws.cell(row=MAT_ROW, column=c).fill = fill
            ws.cell(row=MAT_ROW, column=c).border = thin_border

    # GSM and Vendor rows
    for idx, (_mat, gsm, vendor) in enumerate(columns):
        col = COL_START + idx
        g = ws.cell(row=GSM_ROW, column=col, value=gsm)
        g.font = gsm_font; g.fill = gsm_fill; g.alignment = center; g.border = thin_border
        v = ws.cell(row=VENDOR_ROW, column=col, value=vendor)
        v.font = vendor_font; v.fill = vendor_fill; v.alignment = center; v.border = thin_border

    # TOTAL column header
    total_col = COL_START + len(columns)
    tc = ws.cell(row=MAT_ROW, column=total_col, value="TOTAL")
    tc.font = total_font; tc.fill = total_fill; tc.alignment = center; tc.border = thin_border
    ws.merge_cells(start_row=MAT_ROW, start_column=total_col,
                   end_row=VENDOR_ROW, end_column=total_col)

    # Data rows
    for row_idx, width in enumerate(reel_widths_in_data):
        row = DATA_START + row_idx
        wc = ws.cell(row=row, column=1, value=width)
        wc.font = width_font; wc.fill = width_fill; wc.alignment = center; wc.border = thin_border

        for col_idx, ck in enumerate(col_keys):
            col = COL_START + col_idx
            val = pivot.get(width, {}).get(ck, 0)
            cell = ws.cell(row=row, column=col, value=int(val) if val > 0 else None)
            cell.font = data_font; cell.alignment = right_align; cell.border = thin_border

        rt = row_totals.get(width, 0)
        rtc = ws.cell(row=row, column=total_col, value=int(rt) if rt > 0 else None)
        rtc.font = Font(bold=True, size=9); rtc.alignment = right_align; rtc.border = thin_border

    # TOTAL row
    total_row = DATA_START + len(reel_widths_in_data)
    twc = ws.cell(row=total_row, column=1, value="TOTAL")
    twc.font = total_font; twc.fill = total_fill; twc.alignment = center; twc.border = thin_border

    for col_idx, ck in enumerate(col_keys):
        col = COL_START + col_idx
        ct = col_totals.get(ck, 0)
        cell = ws.cell(row=total_row, column=col, value=int(ct) if ct > 0 else None)
        cell.font = total_font; cell.fill = total_fill; cell.alignment = right_align; cell.border = thin_border

    gtc = ws.cell(row=total_row, column=total_col, value=int(grand_total))
    gtc.font = Font(bold=True, size=11, color="FFFFFF")
    gtc.fill = total_fill; gtc.alignment = right_align; gtc.border = thin_border

    # Auto-fit every column to its widest cell content
    for col_cells in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col_cells[0].column)
        for cell in col_cells:
            if cell.value is not None:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 2, 5)

    ws.freeze_panes = 'B6'
    ws.sheet_properties.pageSetUpPr = openpyxl.worksheet.properties.PageSetupProperties(fitToPage=True)
    ws.page_setup.orientation = 'landscape'

    # Save to buffer
    output = BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f"quickpack_stock_report_{now.strftime('%Y%m%d')}.xlsx"
    return send_file(output, as_attachment=True, download_name=filename,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


# ============================================================================
# PDF STOCK REPORT EXPORT
# ============================================================================

@app.route('/reports/stock/export/pdf', methods=['POST'])
@login_required
def export_stock_report_pdf():
    """Export the overall stock report as a PDF file using xhtml2pdf."""
 