"""
WSGI entry point for production.
Use with Gunicorn: gunicorn wsgi:app
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env for local/manual runs.
load_dotenv()

from app import create_app

# Get Flask environment
env = os.environ.get('FLASK_ENV', 'development')

# Create app
app = create_app()

if __name__ == '__main__':
    # Development only - use Gunicorn in production
    debug = env == 'development'
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5050)),
        debug=debug
    )
