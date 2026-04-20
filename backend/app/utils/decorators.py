"""
Decorators for authentication, authorization, and validation.
"""
from functools import wraps
from flask import request, jsonify, g
from .errors import ApplicationError, AuthenticationError, ValidationError


def require_auth(f):
    """
    Decorator to require valid session/authentication.
    Extracts user_id from session token and stores in Flask's g object.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Get token from Authorization header or cookies
        token = None
        
        # Try Authorization header first (Bearer token)
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header[7:]  # Remove 'Bearer ' prefix
        
        # Fall back to cookies
        if not token:
            token = request.cookies.get('session_token')
        
        if not token:
            raise AuthenticationError("Session token required. Please log in")
        
        # Session validation happens in the service layer
        # Here we just pass the token to the route
        g.session_token = token
        
        return f(*args, **kwargs)
    
    return decorated_function


def validate_json(f):
    """
    Decorator to ensure request has JSON content type.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not request.is_json:
            raise ValidationError("Content-Type must be application/json")
        return f(*args, **kwargs)
    
    return decorated_function


def handle_errors(f):
    """
    Decorator to handle application errors and return proper JSON responses.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except ApplicationError as e:
            response = {
                'success': False,
                **e.to_dict()
            }
            if hasattr(e, 'field') and e.field:
                response['field'] = e.field
            return jsonify(response), e.status_code
        except Exception as e:
            # Log the actual error in production
            response = {
                'success': False,
                'error': 'INTERNAL_ERROR',
                'message': 'An internal error occurred'
            }
            return jsonify(response), 500
    
    return decorated_function
