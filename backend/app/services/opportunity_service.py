"""
Opportunity service - handles CRUD operations for opportunities.
Enforces multi-tenant isolation (users only see their own data).
"""
import uuid
from datetime import datetime
from app.models import Opportunity, User
from app.utils import (
    ValidationError,
    AuthorizationError,
    NotFoundError,
    Validators
)


class OpportunityService:
    """Service for opportunity operations"""

    def _parse_uuid(self, value: str, label: str):
        """Parse incoming UUID strings safely."""
        try:
            return uuid.UUID(str(value))
        except ValueError as exc:
            raise ValidationError(f"Invalid {label}") from exc
    
    def create_opportunity(self, user_id: str, data: dict) -> dict:
        """
        Create a new opportunity.
        
        Args:
            user_id: ID of the creator (from session)
            data: Dictionary with opportunity fields
        
        Returns:
            Created opportunity dictionary
        
        Raises:
            ValidationError: If validation fails
        """
        # Validate input data
        Validators.validate_opportunity_data(data)
        
        # Verify user exists
        parsed_user_id = self._parse_uuid(user_id, 'user_id')
        user = User.get_or_none(User.id == parsed_user_id)
        if not user:
            raise ValidationError("Invalid user")
        
        # Create opportunity
        opportunity = Opportunity.create(
            user=user,
            name=data['name'].strip(),
            description=data['description'].strip(),
            category=data['category'],
            duration=data['duration'].strip(),
            start_date=data['start_date'].strip(),
            skills=data['skills'].strip(),
            future_opportunities=data['future_opportunities'].strip(),
            max_applicants=data.get('max_applicants')
        )
        
        return {
            'message': 'Opportunity created successfully',
            'opportunity': opportunity.to_dict()
        }
    
    def get_user_opportunities(self, user_id: str) -> dict:
        """
        Get all opportunities created by a user.
        
        Args:
            user_id: ID of the user
        
        Returns:
            List of opportunities
        """
        # Verify user exists
        parsed_user_id = self._parse_uuid(user_id, 'user_id')
        user = User.get_or_none(User.id == parsed_user_id)
        if not user:
            raise ValidationError("Invalid user")

        # Fetch opportunities, most recent first
        opportunities = list(
            Opportunity.select()
            .where(Opportunity.user == user)
            .order_by(Opportunity.created_at.desc())
        )
        
        return {
            'opportunities': [opp.to_dict() for opp in opportunities],
            'total': len(opportunities)
        }
    
    def get_opportunity(self, opportunity_id: str, user_id: str) -> dict:
        """
        Get a specific opportunity (with access control).
        
        Args:
            opportunity_id: ID of the opportunity
            user_id: ID of requesting user
        
        Returns:
            Opportunity dictionary
        
        Raises:
            NotFoundError: If opportunity not found
            AuthorizationError: If user doesn't own opportunity
        """
        parsed_opportunity_id = self._parse_uuid(opportunity_id, 'opportunity_id')
        parsed_user_id = self._parse_uuid(user_id, 'user_id')
        opportunity = Opportunity.get_or_none(Opportunity.id == parsed_opportunity_id)
        
        if not opportunity:
            raise NotFoundError("Opportunity not found")
        
        # Check ownership
        if str(opportunity.user_id) != str(parsed_user_id):
            raise AuthorizationError("You do not have permission to view this opportunity")
        
        return {
            'opportunity': opportunity.to_dict()
        }
    
    def update_opportunity(self, opportunity_id: str, user_id: str, data: dict) -> dict:
        """
        Update an existing opportunity.
        
        Args:
            opportunity_id: ID of the opportunity
            user_id: ID of requesting user
            data: Dictionary with fields to update
        
        Returns:
            Updated opportunity dictionary
        
        Raises:
            ValidationError: If validation fails
            NotFoundError: If opportunity not found
            AuthorizationError: If user doesn't own opportunity
        """
        # Validate input data
        Validators.validate_opportunity_data(data)
        
        # Get opportunity
        parsed_opportunity_id = self._parse_uuid(opportunity_id, 'opportunity_id')
        parsed_user_id = self._parse_uuid(user_id, 'user_id')
        opportunity = Opportunity.get_or_none(Opportunity.id == parsed_opportunity_id)
        
        if not opportunity:
            raise NotFoundError("Opportunity not found")
        
        # Check ownership
        if str(opportunity.user_id) != str(parsed_user_id):
            raise AuthorizationError("You do not have permission to edit this opportunity")
        
        # Update fields
        opportunity.name = data['name'].strip()
        opportunity.description = data['description'].strip()
        opportunity.category = data['category']
        opportunity.duration = data['duration'].strip()
        opportunity.start_date = data['start_date'].strip()
        opportunity.skills = data['skills'].strip()
        opportunity.future_opportunities = data['future_opportunities'].strip()
        opportunity.max_applicants = data.get('max_applicants')
        opportunity.updated_at = datetime.utcnow()
        opportunity.save()
        
        return {
            'message': 'Opportunity updated successfully',
            'opportunity': opportunity.to_dict()
        }
    
    def delete_opportunity(self, opportunity_id: str, user_id: str) -> dict:
        """
        Delete an opportunity.
        
        Args:
            opportunity_id: ID of the opportunity
            user_id: ID of requesting user
        
        Returns:
            Success message
        
        Raises:
            NotFoundError: If opportunity not found
            AuthorizationError: If user doesn't own opportunity
        """
        parsed_opportunity_id = self._parse_uuid(opportunity_id, 'opportunity_id')
        parsed_user_id = self._parse_uuid(user_id, 'user_id')
        opportunity = Opportunity.get_or_none(Opportunity.id == parsed_opportunity_id)
        
        if not opportunity:
            raise NotFoundError("Opportunity not found")
        
        # Check ownership
        if str(opportunity.user_id) != str(parsed_user_id):
            raise AuthorizationError("You do not have permission to delete this opportunity")

        opportunity.delete_instance()
        
        return {
            'message': 'Opportunity deleted successfully'
        }
    
    def get_opportunity_card_view(self, user_id: str) -> dict:
        """
        Get opportunities in card format (for UI list view).
        
        Args:
            user_id: ID of the user
        
        Returns:
            List of opportunities in card format
        """
        parsed_user_id = self._parse_uuid(user_id, 'user_id')
        opportunities = list(
            Opportunity.select()
            .where(Opportunity.user == parsed_user_id)
            .order_by(Opportunity.created_at.desc())
        )
        
        return {
            'opportunities': [opp.to_dict_card() for opp in opportunities],
            'total': len(opportunities)
        }
