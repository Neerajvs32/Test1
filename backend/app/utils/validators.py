"""
Input validation utilities.
Validates all incoming user data before processing.
"""
import re
from typing import Dict, Any
from .errors import ValidationError


class Validators:
    """Collection of validation methods"""

    # Email regex pattern
    EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    
    # Category options for opportunities
    VALID_CATEGORIES = [
        'Technology',
        'Business',
        'Design',
        'Marketing',
        'Data Science',
        'Other'
    ]

    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email format"""
        if not email or not isinstance(email, str):
            raise ValidationError("Email is required and must be a string", field="email")
        
        email = email.strip()
        if not Validators.EMAIL_PATTERN.match(email):
            raise ValidationError("Invalid email format", field="email")
        
        return True

    @staticmethod
    def validate_password(password: str) -> bool:
        """Validate password strength (min 8 chars)"""
        if not password or not isinstance(password, str):
            raise ValidationError("Password is required and must be a string", field="password")
        
        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters long", field="password")
        
        return True

    @staticmethod
    def validate_password_match(password: str, confirm_password: str) -> bool:
        """Validate that two passwords match"""
        if password != confirm_password:
            raise ValidationError("Passwords do not match", field="confirm_password")
        
        return True

    @staticmethod
    def validate_required_field(value: Any, field_name: str, field_type: type = str) -> bool:
        """Validate that a field is not empty"""
        if value is None or (isinstance(value, str) and not value.strip()):
            raise ValidationError(f"{field_name} is required", field=field_name)
        
        if not isinstance(value, field_type):
            raise ValidationError(f"{field_name} must be of type {field_type.__name__}", field=field_name)
        
        return True

    @staticmethod
    def validate_opportunity_category(category: str) -> bool:
        """Validate opportunity category"""
        if category not in Validators.VALID_CATEGORIES:
            raise ValidationError(
                f"Invalid category. Must be one of: {', '.join(Validators.VALID_CATEGORIES)}",
                field="category"
            )
        return True

    @staticmethod
    def validate_opportunity_data(data: Dict[str, Any]) -> bool:
        """
        Validate all opportunity fields.
        Required: name, category, duration, start_date, description, skills, future_opportunities
        Optional: max_applicants
        """
        required_fields = ['name', 'category', 'duration', 'start_date', 'description', 'skills', 'future_opportunities']
        
        for field in required_fields:
            if field not in data or not data[field]:
                raise ValidationError(f"{field} is required", field=field)
        
        # Validate category
        Validators.validate_opportunity_category(data['category'])
        
        # Validate name
        if len(str(data['name']).strip()) == 0:
            raise ValidationError("Opportunity name cannot be empty", field="name")
        
        # Validate duration
        if len(str(data['duration']).strip()) == 0:
            raise ValidationError("Duration cannot be empty", field="duration")
        
        # Validate max_applicants if provided
        if 'max_applicants' in data and data['max_applicants']:
            try:
                max_app = int(data['max_applicants'])
                if max_app <= 0:
                    raise ValueError
            except (ValueError, TypeError):
                raise ValidationError("Max applicants must be a positive integer", field="max_applicants")
        
        return True

    @staticmethod
    def validate_signup_data(data: Dict[str, Any]) -> bool:
        """Validate signup form data"""
        required_fields = ['fullname', 'email', 'password', 'confirm_password']
        
        for field in required_fields:
            if field not in data or not data[field]:
                raise ValidationError(f"{field} is required", field=field)
        
        # Validate email
        Validators.validate_email(data['email'])
        
        # Validate password
        Validators.validate_password(data['password'])
        
        # Validate passwords match
        Validators.validate_password_match(data['password'], data['confirm_password'])
        
        # Validate fullname
        if len(str(data['fullname']).strip()) < 2:
            raise ValidationError("Full name must be at least 2 characters", field="fullname")
        
        return True

    @staticmethod
    def validate_login_data(data: Dict[str, Any]) -> bool:
        """Validate login form data"""
        required_fields = ['email', 'password']
        
        for field in required_fields:
            if field not in data or not data[field]:
                raise ValidationError(f"{field} is required", field=field)
        
        Validators.validate_email(data['email'])
        
        return True
