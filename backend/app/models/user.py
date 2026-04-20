"""
User model - represents admin users.
"""
from datetime import datetime
import uuid
from peewee import BooleanField, CharField, DateTimeField, UUIDField
from .base import BaseModel


class User(BaseModel):
    """User model for admin authentication"""

    # Primary key
    id = UUIDField(primary_key=True, default=uuid.uuid4)

    # User info
    fullname = CharField(max_length=255, null=False)
    email = CharField(max_length=255, unique=True, index=True, null=False)
    password_hash = CharField(max_length=255, null=False)

    # Status
    is_active = BooleanField(default=True, null=False)

    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow, null=False)
    updated_at = DateTimeField(default=datetime.utcnow, null=False)
    last_login = DateTimeField(null=True)

    class Meta:
        table_name = 'users'

    def __repr__(self):
        return f"<User {self.email}>"
    
    def to_dict(self):
        """Convert user to dictionary (sensitive fields excluded)"""
        return {
            'id': str(self.id),
            'fullname': self.fullname,
            'email': self.email,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None,
        }
    
    def to_dict_minimal(self):
        """Minimal user info for responses"""
        return {
            'id': str(self.id),
            'fullname': self.fullname,
            'email': self.email,
        }
