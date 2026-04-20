"""
Opportunity model - represents job/internship opportunities created by admins.
"""
from datetime import datetime
import uuid
from peewee import CharField, DateTimeField, ForeignKeyField, IntegerField, TextField, UUIDField
from .base import BaseModel
from .user import User


class Opportunity(BaseModel):
    """Opportunity model - core feature"""

    # Primary key
    id = UUIDField(primary_key=True, default=uuid.uuid4)

    # Foreign key - links to creator (user)
    user = ForeignKeyField(User, backref='opportunities', on_delete='CASCADE', column_name='user_id', index=True)

    # Core fields
    name = CharField(max_length=255, null=False)
    description = TextField(null=False)
    category = CharField(max_length=100, null=False)  # Technology, Business, Design, Marketing, Data Science, Other

    # Duration and dates
    duration = CharField(max_length=100, null=False)  # e.g., "3 months", "6 weeks"
    start_date = CharField(max_length=100, null=False)  # Date string, user-defined format

    # Skills and opportunities
    skills = TextField(null=False)  # Comma-separated or JSON array
    future_opportunities = TextField(null=False)  # Description of future opportunities

    # Optional field
    max_applicants = IntegerField(null=True)

    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow, null=False, index=True)
    updated_at = DateTimeField(default=datetime.utcnow, null=False)

    class Meta:
        table_name = 'opportunities'
        indexes = (
            (('user', 'created_at'), False),
        )

    def __repr__(self):
        return f"<Opportunity {self.name}>"
    
    def to_dict(self):
        """Convert opportunity to dictionary"""
        return {
            'id': str(self.id),
            'name': self.name,
            'description': self.description,
            'category': self.category,
            'duration': self.duration,
            'start_date': self.start_date,
            'skills': self.skills,
            'future_opportunities': self.future_opportunities,
            'max_applicants': self.max_applicants,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
    
    def to_dict_card(self):
        """Minimal view for opportunity cards (list view)"""
        return {
            'id': str(self.id),
            'name': self.name,
            'category': self.category,
            'duration': self.duration,
            'start_date': self.start_date,
            'description': self.description[:150] + '...' if len(self.description) > 150 else self.description,  # Preview
        }
