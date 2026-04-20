"""Routes module - API endpoints"""
from .auth import auth_bp
from .opportunities import opportunity_bp

__all__ = ['auth_bp', 'opportunity_bp']
