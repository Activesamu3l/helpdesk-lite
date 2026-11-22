import os
import time
import logging
from datetime import timedelta
from functools import wraps
from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from models import db, User, Ticket
from forms import LoginForm, RegisterForm, TicketForm, EditDescriptionForm, UpdateStatusForm

app = Flask(__name__)

# Security Configuration & Session Hardening (SR-04)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secure-key-change-in-production-9f8a7b6c')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///helpdesk.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=30)

db.init_app(app)
csrf = CSRFProtect(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'warning'

# Security Audit Logger Setup (SR-06)
audit_logger = logging.getLogger('security_audit')
audit_logger.setLevel(logging.INFO)
file_handler = logging.FileHandler('security_audit.log')
file_handler.setFormatter(logging.Formatter('%(asctime)s | %(levelname)s | %(message)s'))
audit_logger.addHandler(file_handler)

# In-memory Brute-Force Rate Limiter (SR-01)
FAILED_LOGINS = {}
MAX_ATTEMPTS = 5
LOCKOUT_TIME = 300  # 5 minutes

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# Role-Based Access Control Decorator (SR-02)
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            audit_logger.warning(
                f"RBAC_VIOLATION: User={getattr(current_user, 'username', 'Anonymous')} "
                f"attempted admin action on {request.path}"
            )
            abort(403)
        return f(*args, **kwargs)
    return decorated_function

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    form = LoginForm()
    client_ip = request.remote_addr or '127.0.0.1'

    if form.validate_on_submit():
        record = FAILED_LOGINS.get(client_ip, {'count': 0, 'last_attempt': 0})
        if record['count'] >= MAX_ATTEMPTS and (time.time() - record['last_attempt']) < LOCKOUT_TIME:
            audit_logger.warning(f"LOCKOUT_BLOCKED: IP={client_ip} exceeded login rate limit")
            flash('Too many failed login attempts. Please wait 5 minutes.', 'danger')
            return render_template('login.html', form=form), 429

        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            FAILED_LOGINS.pop(client_ip, None)
            login_user(user)
            audit_logger.info(f"LOGIN_SUCCESS: User={user.username} Role={user.role} IP={client_ip}")
            return redirect(url_for('dashboard'))

        record['count'] += 1
        record['last_attempt'] = time.time()
        FAILED_LOGINS[client_ip] = record
        audit_logger.warning(f"LOGIN_FAILED: Username={form.username.data} IP={client_ip}")
        flash('Invalid username or password.', 'danger')

    return render_template('login.html', form=form)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash('Username already exists. Please choose another.', 'warning')
        else:
            new_user = User(username=form.username.data, role='employee')
            new_user.set_password(form.password.data)
            db.session.add(new_user)
            db.session.commit()
            audit_logger.info(f"USER_REGISTERED: User={new_user.username} Role=employee")
            flash('Employee account created successfully. Please sign in.', 'success')
            return redirect(url_for('login'))

    return render_template('register.html', form=form)

@app.route('/logout')
@login_required
def logout():
    audit_logger.info(f"LOGOUT: User={current_user.username}")
    logout_user()
    return redirect(url_for('login'))

@app.route('/', methods=['GET', 'POST'])
@login_required
def dashboard():
    form = TicketForm()
    if form.validate_on_submit():
        # Enforce Separation of Duties: Only Employees submit support tickets
        if current_user.role == 'admin':
            abort(403)
        ticket = Ticket(
            title=form.title.data,
            category=form.category.data,
            priority=form.priority.data,
            description=form.description.data,
            user_id=current_user.id
        )
        db.session.add(ticket)
        db.session.commit()
        audit_logger.info(f"TICKET_CREATED: TicketID={ticket.id} By={current_user.username}")
        flash('Support ticket created.', 'success')
        return redirect(url_for('dashboard'))

    search_query = request.args.get('q', '').strip()
    query = Ticket.query if current_user.role == 'admin' else Ticket.query.filter_by(user_id=current_user.id)

    if search_query:
        query = query.filter(Ticket.title.ilike(f"%{search_query}%"))

    # Ascending order by ID (#1, #2, #3...)
    tickets = query.order_by(Ticket.id.asc()).all()
    return render_template('dashboard.html', tickets=tickets, form=form, search_query=search_query)

@app.route('/ticket/<int:ticket_id>', methods=['GET', 'POST'])
@login_required
def edit_ticket(ticket_id):
    ticket = db.session.get(Ticket, ticket_id)
    if not ticket:
        abort(404)

    # Horizontal Privilege / IDOR Check (SR-02)
    if current_user.role != 'admin' and ticket.user_id != current_user.id:
        audit_logger.warning(
            f"IDOR_BLOCKED: User={current_user.username} attempted to access TicketID={ticket_id}"
        )
        abort(403)

    # Role-separated forms: Admins only change Status; Employees only edit their Description
    form = UpdateStatusForm(obj=ticket) if current_user.role == 'admin' else EditDescriptionForm(obj=ticket)

    if form.validate_on_submit():
        if current_user.role == 'admin':
            ticket.status = form.status.data
            audit_logger.info(f"STATUS_UPDATED: TicketID={ticket.id} Status={ticket.status} ByAdmin={current_user.username}")
            flash(f'Ticket #{ticket.id} status updated to {ticket.status}.', 'success')
        else:
            ticket.description = form.description.data
            audit_logger.info(f"DESCRIPTION_UPDATED: TicketID={ticket.id} ByEmployee={current_user.username}")
            flash('Ticket description updated.', 'success')

        db.session.commit()
        return redirect(url_for('dashboard'))

    return render_template('edit_ticket.html', ticket=ticket, form=form)

@app.route('/ticket/<int:ticket_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_ticket(ticket_id):
    ticket = db.session.get(Ticket, ticket_id)
    if not ticket:
        abort(404)
    db.session.delete(ticket)
    db.session.commit()
    audit_logger.info(f"TICKET_DELETED: TicketID={ticket_id} ByAdmin={current_user.username}")
    flash(f'Ticket #{ticket_id} permanently deleted.', 'info')
    return redirect(url_for('dashboard'))

@app.errorhandler(403)
def forbidden_error(error):
    return render_template('error.html', code=403, message='Access Denied: Insufficient Privileges.'), 403

@app.errorhandler(404)
def not_found_error(error):
    return render_template('error.html', code=404, message='Requested resource was not found.'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('error.html', code=500, message='An unexpected server error occurred.'), 500

def seed_initial_data():
    if not User.query.first():
        admin = User(username='admin', role='admin')
        admin.set_password('AdminPass123!')
        alice = User(username='alice', role='employee')
        alice.set_password('Employee123!')
        bob = User(username='bob', role='employee')
        bob.set_password('Employee123!')
        db.session.add_all([admin, alice, bob])
        db.session.commit()

        t1 = Ticket(title='VPN Connection Timeout', category='Network', priority='High',
                    description='Unable to connect to corporate VPN from home office.', user_id=alice.id)
        t2 = Ticket(title='Requesting Monitor Cable', category='Hardware', priority='Low',
                    description='Need an HDMI cable for dual-screen setup.', user_id=bob.id)
        db.session.add_all([t1, t2])
        db.session.commit()

@app.after_request
def set_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    return response

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_initial_data()
    app.run(host='127.0.0.1', port=5000, debug=False)