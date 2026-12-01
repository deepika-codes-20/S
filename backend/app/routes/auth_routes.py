import re
from flask import Blueprint, request, jsonify, current_app
from sqlalchemy import func
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timezone
from backend.app.models import db, User, CommunityResponder, RevokedToken
from backend.app.auth.tokens import generate_auth_token, decode_auth_token
from backend.app.auth.decorators import token_required


auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')
EMAIL_RE = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')


def normalize_email(value):
    return (value or '').strip().lower()


def valid_password(value):
    return isinstance(value, str) and len(value) >= 8 and len(value) <= 128


@auth_bp.route('/register', methods=['POST'])
def register():
    """Create a normal User account directly with email + password."""
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    email = normalize_email(data.get('email'))
    phone = (data.get('phone') or '').strip()
    password = data.get('password')

    if not name or len(name) > 120:
        return jsonify(success=False, message='Enter your full name (maximum 120 characters).'), 400
    if not EMAIL_RE.fullmatch(email) or len(email) > 160:
        return jsonify(success=False, message='Enter a valid email address (maximum 160 characters).'), 400
    if not phone or not re.fullmatch(r'\+?\d{7,15}', re.sub(r'[\s()-]', '', phone)):
        return jsonify(success=False, message='Enter a valid phone number with 7 to 15 digits.'), 400
    phone = re.sub(r'[\s()-]', '', phone)
    if not valid_password(password):
        return jsonify(success=False, message='Password must contain 8 to 128 characters.'), 400

    user = User.query.filter(func.lower(User.email) == email).first()
    if user:
        if user.role != 'USER' or user.is_active:
            return jsonify(success=False, message='This email is already registered. Please log in.'), 409
        # Allow an incomplete legacy User record to be completed without OTP.
        user.name = name
        user.phone = phone
        user.password_hash = generate_password_hash(password)
        user.email_verified = True
        user.is_active = True
    else:
        if User.query.filter(User.phone == phone).first():
            return jsonify(success=False, message='This phone number is already registered.'), 409
        user = User(
            name=name,
            email=email,
            phone=phone,
            role='USER',
            is_active=True,
            email_verified=True,
            password_hash=generate_password_hash(password)
        )
        db.session.add(user)

    if user.phone != phone:
        phone_owner = User.query.filter(User.phone == phone, User.id != user.id).first()
        if phone_owner:
            return jsonify(success=False, message='This phone number is already registered.'), 409

    db.session.commit()

    token = generate_auth_token(user.id, user.role, token_version=user.token_version)
    return jsonify(
        success=True,
        message='Account created successfully.',
        token=token,
        user=user.to_dict(),
        responder_profile=None
    ), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    email = normalize_email(data.get('email'))
    password = data.get('password') or ''
    selected_role = (data.get('role') or 'USER').strip().upper()

    if not EMAIL_RE.fullmatch(email) or not password:
        return jsonify(success=False, message='Enter your email address and password.'), 400
    if selected_role not in ('USER', 'COMMUNITY_RESPONDER', 'ADMIN'):
        return jsonify(success=False, message='Invalid account type.'), 400

    user = User.query.filter(func.lower(User.email) == email).first()

    try:
        password_matches = bool(
            user and user.password_hash and
            check_password_hash(user.password_hash, password)
        )
    except (ValueError, TypeError):
        password_matches = False

    if not password_matches:
        return jsonify(success=False, message='Incorrect email or password.'), 401

    if user.role != selected_role:
        return jsonify(
            success=False,
            message=f'This account is not registered for {selected_role.replace("_", " ").title()} login.'
        ), 403

    responder_info = None

    if user.role == 'COMMUNITY_RESPONDER':
        responder = CommunityResponder.query.filter_by(user_id=user.id).first()

        if not responder:
            return jsonify(
                success=False,
                message='Responder profile is missing. Contact the administrator.'
            ), 403

        if responder.verification_status == 'PENDING':
            return jsonify(
                success=False,
                message='Your responder account is awaiting administrator approval.'
            ), 403

        if responder.verification_status != 'VERIFIED':
            return jsonify(
                success=False,
                message='Responder access has been rejected or suspended. Contact the administrator.'
            ), 403

        responder_info = responder.to_dict()

    if not user.is_active:
        return jsonify(
            success=False,
            message='This account is deactivated. Contact an administrator.'
        ), 403

    token = generate_auth_token(
        user.id,
        user.role,
        token_version=user.token_version
    )

    return jsonify(
        success=True,
        message='Login successful.',
        token=token,
        user=user.to_dict(),
        responder_profile=responder_info
    ), 200


@auth_bp.route('/responder/setup', methods=['POST'])
def complete_responder_setup():
    """Set a password for an Admin-created responder account.

    No email/OTP verification is required. Admin approval remains a
    separate requirement before responder access is enabled.
    """
    data = request.get_json(silent=True) or {}
    email = normalize_email(data.get('email'))
    password = data.get('password') or ''

    if not EMAIL_RE.fullmatch(email):
        return jsonify(success=False, message='Enter a valid email address.'), 400
    if not valid_password(password):
        return jsonify(success=False, message='Password must contain 8 to 128 characters.'), 400

    user = User.query.filter(func.lower(User.email) == email).first()

    if not user or user.role != 'COMMUNITY_RESPONDER':
        return jsonify(
            success=False,
            message='No responder invitation was found for this email.'
        ), 404

    responder = CommunityResponder.query.filter_by(user_id=user.id).first()

    if not responder or responder.verification_status == 'REJECTED':
        return jsonify(
            success=False,
            message='This responder account is not valid. Contact the administrator.'
        ), 403

    if user.password_hash:
        return jsonify(
            success=False,
            message='This responder account has already been set up. Please log in.'
        ), 409

    user.password_hash = generate_password_hash(password)
    user.email_verified = True
    user.is_active = responder.verification_status == 'VERIFIED'
    responder.availability = 'AVAILABLE' if user.is_active else 'UNAVAILABLE'

    db.session.commit()

    return jsonify(
        success=True,
        message='Password created. Your account will be available after administrator approval.'
    ), 200


@auth_bp.route('/change-password', methods=['POST'])
@token_required
def change_password(current_user):
    data = request.get_json(silent=True) or {}
    current_password = data.get('current_password') or ''
    new_password = data.get('new_password') or ''

    if not current_password or not valid_password(new_password):
        return jsonify(
            success=False,
            message='Enter your current password and a new password of 8 to 128 characters.'
        ), 400

    if not current_user.password_hash or not check_password_hash(
        current_user.password_hash,
        current_password
    ):
        return jsonify(success=False, message='Current password is incorrect.'), 401

    current_user.password_hash = generate_password_hash(new_password)
    current_user.token_version = int(current_user.token_version or 0) + 1
    db.session.commit()

    return jsonify(
        success=True,
        message='Password changed successfully. Please log in again.'
    ), 200


@auth_bp.route('/me', methods=['GET'])
@token_required
def handle_get_current_user(current_user):
    responder_info = (
        current_user.responder_profile.to_dict()
        if current_user.role == 'COMMUNITY_RESPONDER'
        and current_user.responder_profile
        else None
    )

    return jsonify(
        success=True,
        user=current_user.to_dict(),
        responder_profile=responder_info
    ), 200


@auth_bp.route('/logout', methods=['POST'])
@token_required
def handle_logout(current_user):
    header = request.headers.get('Authorization', '')
    parts = header.split()
    token = (
        parts[1]
        if len(parts) == 2 and parts[0].lower() == 'bearer'
        else None
    )

    payload = decode_auth_token(token) if token else {}

    if payload.get('jti') and payload.get('exp'):
        if not RevokedToken.query.filter_by(jti=payload['jti']).first():
            db.session.add(
                RevokedToken(
                    jti=payload['jti'],
                    expires_at=datetime.fromtimestamp(
                        payload['exp'],
                        tz=timezone.utc
                    )
                )
            )
            db.session.commit()

    return jsonify(success=True, message='Logged out successfully.'), 200
