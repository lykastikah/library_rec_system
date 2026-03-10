# app/routes/auth.py
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_user, logout_user, login_required, current_user
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from markupsafe import Markup
from datetime import datetime

from app import db
from app.models.user import User

auth_bp = Blueprint('auth', __name__)


# ── Token helpers ──────────────────────────────────────────────────────────────

def _serializer():
    return URLSafeTimedSerializer(current_app.config['SECRET_KEY'])


def generate_verification_token(email: str) -> str:
    return _serializer().dumps(email, salt='email-verify')


def verify_token(token: str, max_age: int = 86400):
    """Returns email string if valid, None if expired/invalid. Default 24h."""
    try:
        return _serializer().loads(token, salt='email-verify', max_age=max_age)
    except (SignatureExpired, BadSignature):
        return None


# ── Email sender ───────────────────────────────────────────────────────────────

def send_verification_email(user_email: str, username: str) -> bool:
    """Sends verification email. Returns True on success."""
    from app import mail  # imported here to avoid circular imports

    token      = generate_verification_token(user_email)
    verify_url = url_for('auth.verify_email', token=token, _external=True)

    html_body = render_template(
        'auth/email_verify.html',
        username=username,
        verify_url=verify_url
    )
    try:
        msg = Message(
            subject='Verify your SmartLibrary email',
            recipients=[user_email],
            html=html_body
        )
        mail.send(msg)
        return True
    except Exception as e:
        current_app.logger.error(f'[Auth] Verification email failed for {user_email}: {e}')
        return False


# ── Register ───────────────────────────────────────────────────────────────────

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        username         = request.form.get('username', '').strip()
        email            = request.form.get('email', '').strip().lower()
        password         = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        full_name        = request.form.get('full_name', '').strip()

        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'danger')
            return redirect(url_for('auth.register'))

        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'danger')
            return redirect(url_for('auth.register'))

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return redirect(url_for('auth.register'))

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('auth.register'))

        user = User(
            username       = username,
            email          = email,
            full_name      = full_name,
            user_type      = 'patron',
            email_verified = False,
        )
        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        try:
            from app.services.knn_recommender import KNNRecommender
            recommender = KNNRecommender(k=5)
            recommender.fit()
            recommender.generate_for_user(user.user_id, n_recommendations=12, save=True)
            print(f"Generated cold start recommendations for new user: {username}")
        except Exception as e:
            print(f"Error generating recommendations for new user: {e}")

        sent = send_verification_email(email, username)
        if not sent:
            flash(
                'Account created, but we could not send the verification email. '
                'Use the Resend button below.',
                'warning'
            )

        return redirect(url_for('auth.verify_pending', email=email))

    return render_template('auth/register.html')


# ── Email verification routes ─────────────────────────────────────────────────

@auth_bp.route('/verify-pending')
def verify_pending():
    email = request.args.get('email', '')
    return render_template('auth/verify_pending.html', email=email)


@auth_bp.route('/verify/<token>')
def verify_email(token):
    email = verify_token(token)

    if not email:
        return render_template('auth/verify_result.html', verified=False)

    user = User.query.filter_by(email=email).first()
    if not user:
        return render_template('auth/verify_result.html', verified=False)

    if user.email_verified:
        flash('Email already verified — please sign in.', 'info')
        return redirect(url_for('auth.login'))

    user.email_verified = True
    db.session.commit()

    return render_template('auth/verify_result.html', verified=True)


@auth_bp.route('/resend-verification', methods=['GET', 'POST'])
def resend_verification():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        user  = User.query.filter_by(email=email).first()

        if not user:
            flash('No account found with that email.', 'danger')
            return redirect(url_for('auth.verify_pending', email=email))

        if user.email_verified:
            flash('Email already verified — please sign in.', 'info')
            return redirect(url_for('auth.login'))

        sent = send_verification_email(email, user.username)
        if sent:
            flash('Verification email resent! Check your inbox.', 'success')
        else:
            flash('Could not send email right now. Please try again later.', 'danger')

        return redirect(url_for('auth.verify_pending', email=email))

    email = request.args.get('email', '')
    return render_template('auth/verify_pending.html', email=email)


# ── Login ──────────────────────────────────────────────────────────────────────

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember') == 'on'

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):

            if user.account_status != 'active':
                flash('Your account is inactive. Please contact admin.', 'danger')
                return render_template('auth/login.html')

            if not getattr(user, 'email_verified', True):
                flash(
                    Markup(
                        f'Please verify your email before signing in. '
                        f'<a href="{url_for("auth.verify_pending", email=user.email)}" '
                        f'style="color:inherit;font-weight:600;">Resend verification →</a>'
                    ),
                    'warning'
                )
                return render_template('auth/login.html')

            login_user(user, remember=remember)
            flash(f'Welcome back, {user.full_name}!', 'success')

            next_page = request.args.get('next')
            return redirect(next_page if next_page else url_for('main.dashboard'))

        else:
            flash('Invalid username or password', 'danger')

    return render_template('auth/login.html')


# ── Logout ─────────────────────────────────────────────────────────────────────

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully', 'info')
    return redirect(url_for('main.index'))
@auth_bp.route("/test-email")
def test_email():
    from app import mail
    from flask_mail import Message

    msg = Message(
        subject="SmartLibrary Test",
        recipients=["yourpersonalemail@gmail.com"],
        body="If you received this, Flask-Mail works."
    )

    mail.send(msg)

    return "Email sent!"