"""
Authentication service - handles signup, login, password reset.
Business logic lives here, NOT in routes.
"""
import secrets
import uuid
from datetime import datetime
from bcrypt import hashpw, checkpw, gensalt
from flask import current_app
import redis
from redis.exceptions import RedisError

from app.models import User
from app.utils import (
    ApplicationError,
    ValidationError,
    AuthenticationError,
    DuplicateError,
    NotFoundError,
    Validators,
    REDIS_RESET_TOKEN_PREFIX,
    RESET_TOKEN_TTL,
)


class AuthService:
    """Service for authentication operations"""

    @property
    def redis_client(self):
        """Create redis client from current app config."""
        return redis.from_url(current_app.config['REDIS_URL'])
    
    def signup(self, fullname: str, email: str, password: str, confirm_password: str) -> dict:
        """
        Register a new user.
        
        Args:
            fullname: User's full name
            email: User's email
            password: User's password
            confirm_password: Password confirmation
        
        Returns:
            Dictionary with user info
        
        Raises:
            ValidationError: If validation fails
            DuplicateError: If email already exists
        """
        # Validate input
        Validators.validate_signup_data({
            'fullname': fullname,
            'email': email,
            'password': password,
            'confirm_password': confirm_password
        })
        
        # Check if email already exists
        existing_user = User.get_or_none(User.email == email.lower().strip())
        if existing_user:
            raise DuplicateError(f"An account with email '{email}' already exists")
        
        # Hash password
        password_hash = self._hash_password(password)
        
        # Create user
        user = User.create(
            fullname=fullname.strip(),
            email=email.lower().strip(),
            password_hash=password_hash
        )
        
        return {
            'message': 'Account created successfully',
            'user': user.to_dict_minimal()
        }
    
    def login(self, email: str, password: str, remember_me: bool = False) -> dict:
        """
        Authenticate user and create session.
        
        Args:
            email: User's email
            password: User's password
            remember_me: Whether to extend session TTL
        
        Returns:
            Dictionary with session token and user info
        
        Raises:
            ValidationError: If validation fails
            AuthenticationError: If credentials are invalid
        """
        # Validate input
        Validators.validate_login_data({
            'email': email,
            'password': password
        })
        
        # Find user by email
        user = User.get_or_none(User.email == email.lower().strip())
        
        # Verify password (constant time comparison)
        if not user or not self._verify_password(password, user.password_hash):
            raise AuthenticationError("Invalid email or password")
        
        # Update last login
        user.last_login = datetime.utcnow()
        user.updated_at = datetime.utcnow()
        user.save()
        
        # Create session token
        session_token = self._create_session_token(user, remember_me)
        
        return {
            'message': 'Logged in successfully',
            'session_token': session_token,
            'user': user.to_dict_minimal()
        }
    
    def forgot_password(self, email: str) -> dict:
        """
        Initiate password reset.
        
        PRIVACY: Always return success message regardless of email existence.
        
        Args:
            email: User's email
        
        Returns:
            Dictionary with reset token (only if email exists) and generic message
        """
        # Validate email format
        Validators.validate_email(email)
        
        # Find user (don't reveal if exists)
        user = User.get_or_none(User.email == email.lower().strip())
        
        if user:
            # Generate reset token
            reset_token = secrets.token_urlsafe(32)
            reset_link = f"{current_app.config.get('PASSWORD_RESET_LINK_BASE', 'http://127.0.0.1:5050/reset-password')}?token={reset_token}"
            debug_status_link = (
                f"http://127.0.0.1:5050/api/auth/debug/reset-token-status?token={reset_token}"
            )
            
            # Store token in Redis with TTL
            redis_key = f"{REDIS_RESET_TOKEN_PREFIX}{reset_token}"
            try:
                self.redis_client.setex(
                    redis_key,
                    RESET_TOKEN_TTL,
                    str(user.id)
                )
            except RedisError as exc:
                raise ApplicationError(
                    "Password reset service is temporarily unavailable. Please try again.",
                    status_code=503,
                    error_code="SESSION_SERVICE_UNAVAILABLE"
                ) from exc

            # Internal-only logging for development/testing (no real email dispatch yet).
            current_app.logger.info(
                "Password reset link generated for user_id=%s email=%s link=%s expires_in_seconds=%s",
                user.id,
                user.email,
                reset_link,
                RESET_TOKEN_TTL,
            )
            current_app.logger.info("%s", debug_status_link)
        
        # Always return same message (privacy)
        return {
            'message': 'If an account with that email exists, a password reset link has been sent'
        }
    
    def reset_password(self, reset_token: str, new_password: str, confirm_password: str) -> dict:
        """
        Reset user password using reset token.
        
        Args:
            reset_token: Reset token from Redis
            new_password: New password
            confirm_password: Password confirmation
        
        Returns:
            Dictionary with success message
        
        Raises:
            ValidationError: If password validation fails
            AuthenticationError: If token is invalid/expired
        """
        # Validate passwords
        Validators.validate_password(new_password)
        Validators.validate_password_match(new_password, confirm_password)
        
        # Check token in Redis
        redis_key = f"{REDIS_RESET_TOKEN_PREFIX}{reset_token}"
        try:
            user_id = self.redis_client.get(redis_key)
        except RedisError as exc:
            raise ApplicationError(
                "Password reset service is temporarily unavailable. Please try again.",
                status_code=503,
                error_code="SESSION_SERVICE_UNAVAILABLE"
            ) from exc
        
        if not user_id:
            raise AuthenticationError("Invalid or expired reset token")
        
        # Get user and update password
        try:
            parsed_user_id = uuid.UUID(user_id.decode('utf-8') if isinstance(user_id, bytes) else str(user_id))
        except ValueError as exc:
            raise AuthenticationError("Invalid or expired reset token") from exc

        user = User.get_or_none(User.id == parsed_user_id)
        if not user:
            raise NotFoundError("User not found")
        
        # Hash and update password
        user.password_hash = self._hash_password(new_password)
        user.updated_at = datetime.utcnow()
        user.save()
        
        # Delete reset token from Redis
        try:
            self.redis_client.delete(redis_key)
        except RedisError:
            # Password is already changed at this point; do not fail the request.
            pass
        
        return {
            'message': 'Password reset successfully. Please log in with your new password'
        }
    
    def logout(self, session_token: str) -> dict:
        """
        Logout user by invalidating session token.
        
        Args:
            session_token: Session token to invalidate
        
        Returns:
            Dictionary with success message
        """
        # Delete session from Redis
        from app.utils import REDIS_SESSION_PREFIX
        redis_key = f"{REDIS_SESSION_PREFIX}{session_token}"
        try:
            self.redis_client.delete(redis_key)
        except RedisError:
            # Logout should be idempotent from client perspective.
            pass
        
        return {
            'message': 'Logged out successfully'
        }
    
    def _hash_password(self, password: str) -> str:
        """Hash password using bcrypt"""
        salt = gensalt(rounds=current_app.config['BCRYPT_LOG_ROUNDS'])
        return hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    def _verify_password(self, password: str, password_hash: str) -> bool:
        """Verify password against hash"""
        return checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
    
    def _create_session_token(self, user: User, remember_me: bool = False) -> str:
        """
        Create session token and store in Redis.
        
        Args:
            user: User object
            remember_me: Whether to extend TTL
        
        Returns:
            Session token
        """
        from app.utils import REDIS_SESSION_PREFIX, SESSION_TTL_NORMAL, SESSION_TTL_REMEMBER_ME
        
        # Generate token
        session_token = secrets.token_urlsafe(32)
        
        # Determine TTL
        ttl = SESSION_TTL_REMEMBER_ME if remember_me else SESSION_TTL_NORMAL
        
        # Store in Redis
        redis_key = f"{REDIS_SESSION_PREFIX}{session_token}"
        session_data = {
            'user_id': str(user.id),
            'email': user.email,
            'fullname': user.fullname,
            'remember_me': remember_me
        }
        
        # Store as JSON
        import json
        try:
            self.redis_client.setex(
                redis_key,
                ttl,
                json.dumps(session_data)
            )
        except RedisError as exc:
            raise ApplicationError(
                "Session service is temporarily unavailable. Please try again.",
                status_code=503,
                error_code="SESSION_SERVICE_UNAVAILABLE"
            ) from exc
        
        return session_token
    
    def get_session_user(self, session_token: str) -> dict:
        """
        Get user from session token.
        
        Args:
            session_token: Session token
        
        Returns:
            Session data (user_id, email, fullname)
        
        Raises:
            AuthenticationError: If session is invalid/expired
        """
        from app.utils import REDIS_SESSION_PREFIX
        import json
        
        redis_key = f"{REDIS_SESSION_PREFIX}{session_token}"
        try:
            session_data = self.redis_client.get(redis_key)
        except RedisError as exc:
            raise ApplicationError(
                "Session service is temporarily unavailable. Please try again.",
                status_code=503,
                error_code="SESSION_SERVICE_UNAVAILABLE"
            ) from exc
        
        if not session_data:
            raise AuthenticationError("Session expired. Please log in again")
        
        return json.loads(session_data)
