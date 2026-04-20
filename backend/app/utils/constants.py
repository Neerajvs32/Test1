"""
Application constants and configuration values.
"""
import os

# Redis keys
REDIS_SESSION_PREFIX = "session:"
REDIS_RESET_TOKEN_PREFIX = "reset_token:"

# Session TTLs (in seconds)
SESSION_TTL_NORMAL = 24 * 60 * 60  # 1 day
SESSION_TTL_REMEMBER_ME = 30 * 24 * 60 * 60  # 30 days
RESET_TOKEN_TTL = 60 * 60  # 1 hour

# Pagination defaults
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

# Opportunity categories
OPPORTUNITY_CATEGORIES = [
    'Technology',
    'Business',
    'Design',
    'Marketing',
    'Data Science',
    'Other'
]

# Error messages
ERROR_INVALID_EMAIL_PASSWORD = "Invalid email or password"
ERROR_EMAIL_EXISTS = "An account with this email already exists"
ERROR_INVALID_TOKEN = "Invalid or expired reset token"
ERROR_UNAUTHORIZED = "You are not authorized to perform this action"
ERROR_NOT_FOUND = "Resource not found"
ERROR_SESSION_EXPIRED = "Session expired. Please log in again"

# Success messages
MSG_SIGNUP_SUCCESS = "Account created successfully. Please log in"
MSG_LOGIN_SUCCESS = "Logged in successfully"
MSG_PASSWORD_RESET_SENT = "If an account with that email exists, a password reset link has been sent"
MSG_PASSWORD_RESET_SUCCESS = "Password reset successfully. Please log in"
MSG_LOGOUT_SUCCESS = "Logged out successfully"
MSG_OPPORTUNITY_CREATED = "Opportunity created successfully"
MSG_OPPORTUNITY_UPDATED = "Opportunity updated successfully"
MSG_OPPORTUNITY_DELETED = "Opportunity deleted successfully"
