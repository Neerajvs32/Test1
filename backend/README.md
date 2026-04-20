# Qatar Foundation Admin Portal - Backend

Production-quality Admin Portal API built with Flask, PostgreSQL, Redis, and Peewee.

## 📋 Features

- ✅ **Authentication**: Signup, Login, Password Reset, Session Management
- ✅ **Multi-tenant Isolation**: Users only see their own opportunities
- ✅ **Opportunity Management**: Full CRUD operations
- ✅ **Session Management**: Redis-based sessions with "Remember Me"
- ✅ **Security**: Password hashing (bcrypt), input validation, error handling
- ✅ **Production Ready**: Containerized, scalable, well-structured

## 🏗️ Architecture

**Modular Monolith** with clean separation of concerns:

```
app/
├── models/           # Peewee ORM models
├── routes/           # Flask Blueprints (thin endpoints)
├── services/         # Business logic (no route logic here)
├── utils/            # Validators, decorators, constants
└── config.py         # Configuration management
```

**Key Principles:**

- Business logic in services, NOT routes
- Multi-tenant queries filtered at service level
- All inputs validated at route entry
- Proper HTTP status codes and error handling
- Environment-based configuration

## 🚀 Quick Start with Docker

### Prerequisites

- Docker & Docker Compose installed
- Git

### Setup

1. **Clone the repository**

   ```bash
   cd backend
   ```

2. **Create environment file**

   ```bash
   cp .env.example .env
   ```

3. **Start services**

   ```bash
   docker-compose up -d
   ```

   This starts:
   - Flask app on `http://localhost:5000`
   - PostgreSQL on `localhost:5432`
   - Redis on `localhost:6379`

4. **Verify health**
   ```bash
   curl http://localhost:5000/api/health
   ```

## 📦 Manual Setup (Development)

### Prerequisites

- Python 3.13+
- PostgreSQL 13+
- Redis 6+

### Installation

1. **Create virtual environment**

   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Setup environment**

   ```bash
   cp .env.example .env
   ```

4. **Create `.env` with your local config**

   ```
   FLASK_ENV=development
   DATABASE_URL=postgresql://<user>:<password>@<host>/<db>?sslmode=require
   REDIS_URL=redis://localhost:6379/0
   SECRET_KEY=your-secret-key
   PORT=5050
   ```

5. **Run application**

   ```bash
   python wsgi.py
   ```

   App runs on `http://localhost:5050` for manual mode.

## 🔌 API Endpoints

### Authentication

**POST /api/auth/signup**

```json
{
  "fullname": "Admin Name",
  "email": "admin@example.com",
  "password": "password123",
  "confirm_password": "password123"
}
```

**POST /api/auth/login**

```json
{
  "email": "admin@example.com",
  "password": "password123",
  "remember_me": false
}
```

**POST /api/auth/forgot-password**

```json
{
  "email": "admin@example.com"
}
```

**POST /api/auth/reset-password**

```json
{
  "reset_token": "token_value",
  "new_password": "newpassword123",
  "confirm_password": "newpassword123"
}
```

**GET /api/auth/debug/reset-token-status?token=<reset_token>**

- Debug-only endpoint (works only when `FLASK_ENV=development` / debug mode)
- Returns Redis TTL/status for a reset token
- Intended for QA/manual verification only

**POST /api/auth/logout**
(Requires authentication)

**GET /api/auth/me**
(Requires authentication)

### Opportunities

All endpoints require authentication (Bearer token or session cookie)

**GET /api/opportunities**

- Get all user's opportunities
- Response: `{ opportunities: [...], total: 5 }`

**POST /api/opportunities**

```json
{
  "name": "Full Stack Developer",
  "category": "Technology",
  "duration": "3 months",
  "start_date": "2025-05-01",
  "description": "Work on modern web applications",
  "skills": "Python, React, PostgreSQL",
  "future_opportunities": "Potential for full-time position",
  "max_applicants": 10
}
```

**GET /api/opportunities/:id**

- Get opportunity details

**PUT /api/opportunities/:id**

- Update opportunity (same fields as POST)

**DELETE /api/opportunities/:id**

- Delete opportunity

**GET /api/opportunities/cards**

- Get opportunities in card format (list view)

## 🔐 Authentication Flow

### Session Management

- Sessions stored in Redis with expiration
- Session tokens passed as:
  - `Authorization: Bearer <token>` (header)
  - `session_token` (HTTP-only cookie)

### Remember Me

- Normal session: 1 day TTL
- Remember Me: 30 days TTL

### Password Reset

- Token expires after 1 hour
- Always returns same message (privacy protection)
- Token stored in Redis, never in database
- Forgot-password logs an internal debug URL in this format for easy copy/paste:
  - `http://127.0.0.1:5050/api/auth/debug/reset-token-status?token=<reset_token>`
- Debug endpoint interpretation:
  - `ttl_seconds > 0` -> token is active
  - `ttl_seconds = -2` -> token expired or not found
  - `ttl_seconds = -1` -> key exists without expiry (should not happen in this flow)
- If debug endpoint returns 404:
  - Ensure you are calling `/api/auth/debug/reset-token-status` (not `/debug/reset-password`)
  - Ensure backend is running and reachable on the same host/port
  - Ensure app is in debug mode (endpoint is disabled outside debug mode)

## 🗄️ Database Schema

### Users Table

```sql
- id (UUID, PK)
- fullname (String)
- email (String, Unique)
- password_hash (String)
- is_active (Boolean)
- created_at (DateTime)
- updated_at (DateTime)
- last_login (DateTime)
```

### Opportunities Table

```sql
- id (UUID, PK)
- user_id (UUID, FK → users)
- name (String)
- description (Text)
- category (String)
- duration (String)
- start_date (String)
- skills (Text)
- future_opportunities (Text)
- max_applicants (Integer, nullable)
- created_at (DateTime)
- updated_at (DateTime)
```

**Multi-tenant Isolation:**
All queries filter by `user_id` at service level

## 🛡️ Security Features

1. **Password Security**
   - Hashed with bcrypt (12 rounds)
   - Never exposed in responses

2. **Input Validation**
   - Email format validation
   - Password strength requirements (8+ chars)
   - Field-level validation in services

3. **Authentication**
   - Session tokens are cryptographically secure
   - HTTP-only cookies prevent XSS
   - CORS configured for frontend

4. **Error Handling**
   - No sensitive info in error messages
   - Proper HTTP status codes
   - Unified error response format

5. **Privacy**
   - Forgot password doesn't reveal email existence
   - Users can only access their own data

## 📊 Error Responses

All errors follow this format:

```json
{
  "success": false,
  "error": "ERROR_CODE",
  "message": "Human-readable message",
  "field": "field_name (optional)"
}
```

**Error Codes:**

- `VALIDATION_ERROR` (400)
- `AUTHENTICATION_ERROR` (401)
- `AUTHORIZATION_ERROR` (403)
- `NOT_FOUND` (404)
- `DUPLICATE_ERROR` (409)
- `INTERNAL_ERROR` (500)

## 🚀 Production Deployment

1. **Set environment to production**

   ```bash
   FLASK_ENV=production
   ```

2. **Use strong secrets**

   ```bash
   SECRET_KEY=$(openssl rand -hex 32)
   ```

3. **Enable HTTPS**

   ```bash
   SESSION_COOKIE_SECURE=True
   ```

4. **Use production database**

   ```bash
   DATABASE_URL=postgresql://<user>:<password>@<host>/<db>?sslmode=require
   REDIS_URL=redis://prod-redis.example.com:6379/0
   ```

5. **Scale with Gunicorn**
   ```bash
   gunicorn --bind 0.0.0.0:5000 --workers 8 --timeout 60 wsgi:app
   ```

## 📝 Logs & Monitoring

**View logs:**

```bash
docker-compose logs -f app
```

**Access database:**

```bash
docker exec -it certifyme_postgres psql -U admin -d certifyme
```

**Access Redis:**

```bash
docker exec -it certifyme_redis redis-cli
```

## 🧪 Testing

Run tests (when added):

```bash
pytest tests/ -v
```

## 📚 Development

**Add new route:**

1. Create endpoint in `routes/`
2. Add business logic to `services/`
3. Register blueprint in `app/__init__.py`

**Update database:**

1. Modify model in `models/`
2. Run migrations (Alembic can be added)

**Add validation:**

1. Add method to `Validators` class
2. Call in service layer

## 🤝 Contributing

1. Follow the modular structure
2. Keep business logic in services
3. Validate all inputs
4. Handle errors properly
5. Add comments for complex logic

## 📄 License

Private project for Qatar Foundation

## 🆘 Support

For issues or questions, contact the development team.

---

**Built with ❤️ using Flask, PostgreSQL, and Redis**
