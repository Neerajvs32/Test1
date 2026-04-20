"""
Authentication routes - signup, login, forgot password, logout.
Routes are thin - business logic is in services.
"""
from flask import Blueprint, request, jsonify, g, make_response, current_app
from redis.exceptions import RedisError
from app.services import AuthService
from app.utils import (
    handle_errors,
    require_auth,
    validate_json,
    ApplicationError,
    AuthenticationError,
    ValidationError,
    REDIS_RESET_TOKEN_PREFIX,
)

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')
auth_service = AuthService()


@auth_bp.route('/signup', methods=['POST'])
@handle_errors
@validate_json
def signup():
    """
    Signup endpoint.
    
    Request body:
    {
        "fullname": "Admin Name",
        "email": "admin@example.com",
        "password": "password123",
        "confirm_password": "password123"
    }
    """
    data = request.get_json()
    
    result = auth_service.signup(
        fullname=data.get('fullname', ''),
        email=data.get('email', ''),
        password=data.get('password', ''),
        confirm_password=data.get('confirm_password', '')
    )
    
    return jsonify({
        'success': True,
        'message': result['message'],
        'user': result['user']
    }), 201


@auth_bp.route('/login', methods=['POST'])
@handle_errors
@validate_json
def login():
    """
    Login endpoint.
    
    Request body:
    {
        "email": "admin@example.com",
        "password": "password123",
        "remember_me": false
    }
    
    Response includes session token in body and cookie.
    """
    data = request.get_json()
    
    result = auth_service.login(
        email=data.get('email', ''),
        password=data.get('password', ''),
        remember_me=data.get('remember_me', False)
    )
    
    # Create response with session token in body
    response = make_response(jsonify({
        'success': True,
        'message': result['message'],
        'session_token': result['session_token'],
        'user': result['user']
    }), 200)
    
    # Also set session token as secure HTTP-only cookie
    response.set_cookie(
        'session_token',
        result['session_token'],
        httponly=True,
        secure=True,
        samesite='Lax',
        max_age=30*24*60*60 if data.get('remember_me') else 24*60*60
    )
    
    return response


@auth_bp.route('/forgot-password', methods=['POST'])
@handle_errors
@validate_json
def forgot_password():
    """
    Forgot password endpoint.
    
    Request body:
    {
        "email": "admin@example.com"
    }
    
    Always returns success message (privacy protection).
    """
    data = request.get_json()
    
    result = auth_service.forgot_password(
        email=data.get('email', '')
    )
    
    return jsonify({
        'success': True,
        'message': result['message']
    }), 200


@auth_bp.route('/reset-password', methods=['POST'])
@handle_errors
@validate_json
def reset_password():
    """
    Reset password endpoint.
    
    Request body:
    {
        "reset_token": "token_from_email",
        "new_password": "newpassword123",
        "confirm_password": "newpassword123"
    }
    """
    data = request.get_json()
    
    result = auth_service.reset_password(
        reset_token=data.get('reset_token', ''),
        new_password=data.get('new_password', ''),
        confirm_password=data.get('confirm_password', '')
    )
    
    return jsonify({
        'success': True,
        'message': result['message']
    }), 200


@auth_bp.route('/logout', methods=['POST'])
@handle_errors
@require_auth
def logout():
    """
    Logout endpoint - invalidates session.
    Requires: Authorization header with Bearer token or session_token cookie
    """
    session_token = g.session_token
    
    result = auth_service.logout(session_token)
    
    response = make_response(jsonify({
        'success': True,
        'message': result['message']
    }), 200)
    
    # Clear session cookie
    response.delete_cookie('session_token')
    
    return response


@auth_bp.route('/me', methods=['GET'])
@handle_errors
@require_auth
def get_current_user():
    """
    Get current logged-in user info.
    Requires: Authorization header with Bearer token or session_token cookie
    """
    try:
        session_token = g.session_token
        session_data = auth_service.get_session_user(session_token)
        
        return jsonify({
            'success': True,
            'user': {
                'id': session_data['user_id'],
                'email': session_data['email'],
                'fullname': session_data['fullname']
            }
        }), 200
    except AuthenticationError as e:
        raise e


@auth_bp.route('/debug/reset-token-status', methods=['GET'])
@handle_errors
def debug_reset_token_status():
    """
    Debug-only endpoint to inspect password reset token status.

    Query params:
        token: reset token string

    Response:
        {
            "success": true,
            "token": "...",
            "redis_key": "reset_token:...",
            "exists": true,
            "ttl_seconds": 3520,
            "expired": false,
            "has_expiry": true
        }
    """
    if not current_app.debug:
        raise ApplicationError("Endpoint not found", status_code=404, error_code="NOT_FOUND")

    token = (request.args.get('token') or '').strip()
    if not token:
        raise ValidationError("Query parameter 'token' is required", field="token")

    redis_key = f"{REDIS_RESET_TOKEN_PREFIX}{token}"

    try:
        ttl_seconds = auth_service.redis_client.ttl(redis_key)
    except RedisError as exc:
        raise ApplicationError(
            "Session service is temporarily unavailable. Please try again.",
            status_code=503,
            error_code="SESSION_SERVICE_UNAVAILABLE"
        ) from exc

    exists = ttl_seconds != -2

    return jsonify({
        'success': True,
        'token': token,
        'redis_key': redis_key,
        'exists': exists,
        'ttl_seconds': ttl_seconds,
        'expired': ttl_seconds == -2,
        'has_expiry': ttl_seconds >= 0,
    }), 200
