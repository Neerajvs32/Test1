"""
Opportunity routes - CRUD operations for opportunities.
All routes require authentication.
"""
from flask import Blueprint, request, jsonify, g
from app.services import AuthService, OpportunityService
from app.utils import (
    handle_errors,
    require_auth,
    validate_json
)

opportunity_bp = Blueprint('opportunities', __name__, url_prefix='/api/opportunities')
auth_service = AuthService()
opportunity_service = OpportunityService()


def _get_user_id_from_session():
    """Extract user_id from session token"""
    session_token = g.session_token
    session_data = auth_service.get_session_user(session_token)
    return session_data['user_id']


@opportunity_bp.route('', methods=['GET'])
@handle_errors
@require_auth
def get_opportunities():
    """
    Get all opportunities for logged-in user.
    
    Response:
    {
        "success": true,
        "opportunities": [...],
        "total": 5
    }
    """
    user_id = _get_user_id_from_session()
    
    result = opportunity_service.get_user_opportunities(user_id)
    
    return jsonify({
        'success': True,
        'opportunities': result['opportunities'],
        'total': result['total']
    }), 200


@opportunity_bp.route('', methods=['POST'])
@handle_errors
@require_auth
@validate_json
def create_opportunity():
    """
    Create a new opportunity.
    
    Request body:
    {
        "name": "Full Stack Developer",
        "category": "Technology",
        "duration": "3 months",
        "start_date": "2025-05-01",
        "description": "Work on modern web apps...",
        "skills": "Python, React, PostgreSQL",
        "future_opportunities": "Potential for full-time position",
        "max_applicants": 10
    }
    
    Required: All except max_applicants
    """
    user_id = _get_user_id_from_session()
    data = request.get_json()
    
    result = opportunity_service.create_opportunity(user_id, data)
    
    return jsonify({
        'success': True,
        'message': result['message'],
        'opportunity': result['opportunity']
    }), 201


@opportunity_bp.route('/<opportunity_id>', methods=['GET'])
@handle_errors
@require_auth
def get_opportunity(opportunity_id):
    """
    Get details of a specific opportunity.
    
    Response:
    {
        "success": true,
        "opportunity": {...}
    }
    """
    user_id = _get_user_id_from_session()
    
    result = opportunity_service.get_opportunity(opportunity_id, user_id)
    
    return jsonify({
        'success': True,
        'opportunity': result['opportunity']
    }), 200


@opportunity_bp.route('/<opportunity_id>', methods=['PUT'])
@handle_errors
@require_auth
@validate_json
def update_opportunity(opportunity_id):
    """
    Update an existing opportunity.
    
    Request body: Same as create, all fields required.
    """
    user_id = _get_user_id_from_session()
    data = request.get_json()
    
    result = opportunity_service.update_opportunity(opportunity_id, user_id, data)
    
    return jsonify({
        'success': True,
        'message': result['message'],
        'opportunity': result['opportunity']
    }), 200


@opportunity_bp.route('/<opportunity_id>', methods=['DELETE'])
@handle_errors
@require_auth
def delete_opportunity(opportunity_id):
    """
    Delete an opportunity.
    
    Response:
    {
        "success": true,
        "message": "Opportunity deleted successfully"
    }
    """
    user_id = _get_user_id_from_session()
    
    result = opportunity_service.delete_opportunity(opportunity_id, user_id)
    
    return jsonify({
        'success': True,
        'message': result['message']
    }), 200


@opportunity_bp.route('/cards', methods=['GET'])
@handle_errors
@require_auth
def get_opportunity_cards():
    """
    Get opportunities in card format (compact view for list).
    
    Response:
    {
        "success": true,
        "opportunities": [...],
        "total": 5
    }
    """
    user_id = _get_user_id_from_session()
    
    result = opportunity_service.get_opportunity_card_view(user_id)
    
    return jsonify({
        'success': True,
        'opportunities': result['opportunities'],
        'total': result['total']
    }), 200


@opportunity_bp.errorhandler(404)
def opportunity_not_found(e):
    """Handle 404 for opportunities endpoints"""
    return jsonify({
        'success': False,
        'error': 'NOT_FOUND',
        'message': 'Opportunity not found'
    }), 404
