"""
Flask application factory.
Creates and configures the Flask app with all extensions and blueprints.
"""
from flask import Flask, jsonify
from flask_cors import CORS
from playhouse.db_url import connect

from app.config import get_config
from app.models import db, User, Opportunity
from app.routes import auth_bp, opportunity_bp
from app.utils import ApplicationError


def create_app(config=None):
    """
    Create and configure the Flask application.
    
    Args:
        config: Optional config object (for testing)
    
    Returns:
        Configured Flask app
    """
    app = Flask(__name__)
    
    # Load configuration
    if config is None:
        config = get_config()
    app.config.from_object(config)
    
    # Initialize database (Peewee)
    database = connect(app.config['DATABASE_URL'])
    db.initialize(database)

    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3000", "http://localhost:5173", "*"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True
        }
    })
    
    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(opportunity_bp)
    
    # Register error handlers
    @app.errorhandler(ApplicationError)
    def handle_app_error(error):
        response = {
            'success': False,
            **error.to_dict()
        }
        return jsonify(response), error.status_code
    
    @app.errorhandler(400)
    def handle_bad_request(e):
        return jsonify({
            'success': False,
            'error': 'BAD_REQUEST',
            'message': str(e)
        }), 400
    
    @app.errorhandler(404)
    def handle_not_found(e):
        return jsonify({
            'success': False,
            'error': 'NOT_FOUND',
            'message': 'Endpoint not found'
        }), 404
    
    @app.errorhandler(500)
    def handle_internal_error(e):
        return jsonify({
            'success': False,
            'error': 'INTERNAL_ERROR',
            'message': 'An internal error occurred'
        }), 500
    
    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            'success': True,
            'status': 'healthy',
            'service': 'Qatar Foundation Admin Portal API'
        }), 200
    
    # API info endpoint
    @app.route('/api', methods=['GET'])
    def api_info():
        return jsonify({
            'success': True,
            'api': 'Qatar Foundation Admin Portal',
            'version': '1.0.0',
            'endpoints': {
                'auth': '/api/auth',
                'opportunities': '/api/opportunities',
                'health': '/api/health'
            }
        }), 200
    
    @app.before_request
    def _connect_db():
        if db.obj is not None and db.obj.is_closed():
            db.obj.connect(reuse_if_open=True)

    @app.teardown_request
    def _close_db(exception):
        if db.obj is not None and not db.obj.is_closed():
            db.obj.close()

    # Database initialization
    if db.obj is not None and db.obj.is_closed():
        db.obj.connect(reuse_if_open=True)
    db.obj.create_tables([User, Opportunity], safe=True)
    db.obj.close()
    
    return app
