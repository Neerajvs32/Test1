# Admin Portal Backend - Architecture & Implementation Guide

## 📐 ARCHITECTURE OVERVIEW

### Modular Monolith Design

The backend follows a **modular monolith** pattern - NOT microservices. This provides:

- ✅ Simplicity (single codebase)
- ✅ Easy transactions across features
- ✅ Better for small-to-medium teams
- ✅ Can scale horizontally with Gunicorn workers

```
┌─────────────────────────────────────────────────────────┐
│                    REQUEST FLOW                          │
├─────────────────────────────────────────────────────────┤
│                                                           │
│  Client Request                                          │
│       ↓                                                   │
│  Route Handler (@route)                                  │
│       ↓                                                   │
│  Decorator Layer                                         │
│  - require_auth    → Extract session                     │
│  - validate_json   → Check content-type                  │
│  - handle_errors   → Catch exceptions                    │
│       ↓                                                   │
│  Input Validation (Validators)                           │
│  - Email format    → raise ValidationError if invalid    │
│  - Password length → raise ValidationError if weak       │
│  - Required fields → raise ValidationError if missing    │
│       ↓                                                   │
│  Service Layer (Business Logic)                          │
│  - AUTH_SERVICE.login()                                  │
│    • Verify credentials                                  │
│    • Create session in Redis                             │
│    • Update last_login                                   │
│  - OPPORTUNITY_SERVICE.create_opportunity()              │
│    • Link to user_id (multi-tenant)                      │
│    • Save to PostgreSQL                                  │
│    • Return created object                               │
│       ↓                                                   │
│  Database Operations (Models + ORM)                      │
│  - User.get_or_none(...)                                 │
│  - model.save()                                          │
│       ↓                                                   │
│  Response Formatter                                      │
│  - Convert models to dict                                │
│  - Include only safe fields                              │
│  - Return with proper status code                        │
│       ↓                                                   │
│  Client Response (JSON)                                  │
│                                                           │
└─────────────────────────────────────────────────────────┘
```

### Separation of Concerns

**Routes** (Thin Layer)

```python
# ONLY for HTTP stuff
@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()  # HTTP
    result = auth_service.login(...)  # Business logic elsewhere
    return jsonify(result), 200  # HTTP
```

**Services** (Business Logic)

```python
# ALL business logic lives here
class AuthService:
    def login(self, email, password, remember_me):
        # Validate
        # Query DB
        # Hash/compare passwords
        # Create session
        # Return data (NO Flask objects)
        return {...}
```

**Models** (Data Layer)

```python
# Peewee ORM - database schema
class User(db.Model):
    id = db.Column(...)
    email = db.Column(...)
    def to_dict(self):  # Convert to safe dict
        return {...}
```

**Utils** (Shared Helpers)

```python
# Validators, decorators, exceptions
Validators.validate_email()
@require_auth  # Decorator
raise ValidationError()  # Exception
```

---

## 🔐 AUTHENTICATION SYSTEM

### Session Flow (Redis-Based)

```
USER SIGNS UP
├─ Validate email/password
├─ Hash password (bcrypt)
├─ Create User in PostgreSQL
└─ Return success

USER LOGS IN
├─ Find user by email
├─ Verify password (bcrypt.checkpw)
├─ Generate session_token (secrets.token_urlsafe)
├─ Store in Redis: session:{token} → {user_id, email, remember_me}
│  └─ TTL: 1 day (normal) or 30 days (remember_me)
├─ Set HTTP-only cookie
├─ Return token + user info
└─ Client stores for future requests

USER MAKES REQUEST
├─ Send Authorization header OR cookie
├─ App checks decorator @require_auth
├─ Looks up session in Redis
├─ If found → extract user_id
├─ If expired → raise SessionError (401)
└─ Continue request

USER LOGS OUT
├─ Delete session from Redis
├─ Clear cookie
└─ Future requests fail (no session)

USER FORGETS PASSWORD
├─ Always return same message (privacy)
├─ If email exists:
│  ├─ Generate reset_token (secrets.token_urlsafe)
│  ├─ Store in Redis: reset_token:{token} → user_id
│  │  └─ TTL: 1 hour
│  └─ Simulate sending link (log internally)
└─ Response: "If email exists, link sent"

USER RESETS PASSWORD
├─ Lookup token in Redis
├─ If not found → raise AuthenticationError
├─ If found:
│  ├─ Hash new password (bcrypt)
│  ├─ Update User.password_hash in PostgreSQL
│  ├─ Delete token from Redis
│  └─ Return success
└─ User can now login with new password
```

### Why Redis for Sessions?

| Feature     | SQLite/DB      | Redis            | Choice   |
| ----------- | -------------- | ---------------- | -------- |
| Speed       | Slow           | Fast (in-memory) | ✅ Redis |
| TTL Support | Manual cleanup | Built-in TTL     | ✅ Redis |
| Distributed | Single node    | Multi-node ready | ✅ Redis |
| Use Case    | Durable data   | Temporary data   | ✅ Redis |

### Password Security

```python
# Signup
password = "MyPassword123"
salt = gensalt(rounds=12)  # 12 rounds = ~100ms hash time
hash = hashpw(password.encode(), salt)  # Store this
# Result: bcrypt hash, NOT reversible

# Login
password_input = "MyPassword123"
is_valid = checkpw(password_input.encode(), stored_hash.encode())
# Constant-time comparison (prevents timing attacks)
```

---

## 🗄️ MULTI-TENANT ISOLATION

### The Problem

Without proper isolation, user A could see user B's opportunities.

### The Solution

**Every query filters by user_id:**

```python
# Service layer - ENFORCED
def get_user_opportunities(self, user_id):
    # ALWAYS filter by user_id
    opportunities = Opportunity.select().where(Opportunity.user == user_id)
    return opportunities
    # ✅ User can ONLY see their own

def update_opportunity(self, opportunity_id, user_id, data):
    opportunity = Opportunity.get_or_none(Opportunity.id == opportunity_id)

    # ALWAYS verify ownership
    if str(opportunity.user_id) != str(user_id):
        raise AuthorizationError()  # 403 Forbidden

    # Only then update
    opportunity.name = data['name']
    opportunity.save()
    # ✅ User can ONLY edit their own
```

### Foreign Key Cascade

```sql
-- When user deleted, cascade delete all their opportunities
ALTER TABLE opportunities
ADD CONSTRAINT fk_user_id
FOREIGN KEY (user_id) REFERENCES users(id)
ON DELETE CASCADE
```

---

## 📊 DATABASE DESIGN

### Why PostgreSQL?

- ✅ ACID transactions (data safety)
- ✅ Foreign keys (referential integrity)
- ✅ JSON support (future-proof)
- ✅ Better than SQLite for production
- ✅ Scales horizontally with read replicas

### Schema (Peewee)

```python
# User Table
id (UUID PK)           # e.g., 550e8400-e29b-41d4-a716-446655440000
fullname (String)      # e.g., "Ahmed Al-Kaabi"
email (String UNIQUE)  # e.g., "ahmed@qf.org.qa"
password_hash (String) # bcrypt hash
is_active (Boolean)    # Default True
created_at (DateTime)  # When signup
updated_at (DateTime)  # Last modified
last_login (DateTime)  # Last successful login

# Opportunity Table
id (UUID PK)
user_id (UUID FK)                   # Links to user
name (String)                       # "Data Science Internship"
category (String)                   # Enum: Tech, Business, Design, etc.
duration (String)                   # "3 months", "6 weeks"
start_date (String)                 # User-defined format
description (Text)                  # Long description
skills (Text)                       # Comma-separated
future_opportunities (Text)         # Career path info
max_applicants (Integer, nullable)  # Optional limit
created_at (DateTime)
updated_at (DateTime)

# Indexes
- users.email (UNIQUE, for login)
- opportunities.user_id (for filtering by user)
- opportunities.created_at (for sorting)
- opportunities (user_id, created_at) - composite for efficiency
```

### Relationships (Peewee)

```python
class User(db.Model):
    opportunities = db.relationship(
        'Opportunity',
        backref='creator',              # Access user from opportunity
        cascade='all, delete-orphan',   # Delete opps when user deleted
        foreign_keys='Opportunity.user_id'
    )

class Opportunity(db.Model):
    user_id = db.Column(UUID, ForeignKey('users.id', ondelete='CASCADE'))
    creator = db.relationship('User', back_populates='opportunities')
    # ✅ Automatic cleanup on user deletion
```

---

## 🛡️ INPUT VALIDATION & ERROR HANDLING

### Validation Layer

```
Request JSON
    ↓
Route Handler receives request
    ↓
Validators.validate_signup_data()
├─ Check fullname exists & >= 2 chars
├─ Check email format (regex)
├─ Check password >= 8 chars
├─ Check passwords match
└─ Raise ValidationError (400) if any fail
    ↓
Service receives validated data
    ↓
Additional business validation
├─ Check email not already used
├─ Check user exists (for update)
└─ Raise DuplicateError/NotFoundError if fail
    ↓
Process request (safe to proceed)
```

### Error Response Format

```json
{
  "success": false,
  "error": "VALIDATION_ERROR",
  "message": "Email must be valid format",
  "field": "email"
}
```

**HTTP Status Codes:**

- 200 OK - Success
- 201 Created - New resource
- 400 Bad Request - Validation failed
- 401 Unauthorized - Not logged in / Invalid token
- 403 Forbidden - Logged in but no permission
- 404 Not Found - Resource doesn't exist
- 409 Conflict - Duplicate email
- 500 Internal Error - Unexpected error

### Exception Hierarchy

```python
ApplicationError (base)
├─ ValidationError (400)
├─ AuthenticationError (401)
├─ AuthorizationError (403)
├─ NotFoundError (404)
├─ DuplicateError (409)
└─ SessionError (401)
```

---

## 🔌 API ENDPOINT PATTERNS

### Standard Response Format

**Success:**

```json
{
  "success": true,
  "message": "Action completed",
  "data": {...},
  "total": 5
}
```

**Error:**

```json
{
  "success": false,
  "error": "ERROR_CODE",
  "message": "What went wrong"
}
```

### Authentication Flow

**Header-based (Postman, fetch, axios):**

```
Authorization: Bearer eyJ...token...
```

**Cookie-based (Browser):**

```
Cookie: session_token=eyJ...token...
```

Both work. Cookie is set at login.

### CRUD Operations Pattern

```python
# CREATE
@app.route('/api/opportunities', methods=['POST'])
def create():
    # Validate input
    # Call service.create(user_id, data)
    # Return 201 with created object

# READ
@app.route('/api/opportunities', methods=['GET'])
def get_all():
    # Call service.get_all(user_id)
    # Return 200 with list

@app.route('/api/opportunities/<id>', methods=['GET'])
def get_one(id):
    # Call service.get_one(id, user_id)  # Verify ownership
    # Return 200 with object

# UPDATE
@app.route('/api/opportunities/<id>', methods=['PUT'])
def update(id):
    # Validate input
    # Call service.update(id, user_id, data)  # Verify ownership
    # Return 200 with updated object

# DELETE
@app.route('/api/opportunities/<id>', methods=['DELETE'])
def delete(id):
    # Call service.delete(id, user_id)  # Verify ownership
    # Return 200 with success message
```

---

## 🔧 CONFIGURATION MANAGEMENT

### Environment Variables

```bash
# Flask
FLASK_ENV=development              # development, testing, production
SECRET_KEY=your-secret-here        # Used for session signing

# Database
DATABASE_URL=postgresql://<user>:<password>@<host>/<db>?sslmode=require
DB_PORT=5432
DB_USER=admin
DB_PASSWORD=admin
DB_NAME=certifyme

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_URL=redis://localhost:6379/0

# Security
BCRYPT_LOG_ROUNDS=12               # Higher = slower but more secure

# Server
PORT=5050
```

### Config Classes

```python
class DevelopmentConfig:
    DEBUG = True
    DB_LOG_QUERIES = True  # Log SQL queries

class ProductionConfig:
    DEBUG = False
    SESSION_COOKIE_SECURE = True  # HTTPS only

# Auto-select based on FLASK_ENV
config = get_config()
```

---

## 🐳 DOCKER & DEPLOYMENT

### Container Architecture

```
┌─────────────────────────────────────────┐
│     Docker Network: certifyme_network    │
├─────────────────────────────────────────┤
│                                          │
│  ┌──────────┐  ┌──────────┐  ┌────────┐ │
│  │  PostgreSQL  │  │  Redis  │  │  Flask  │ │
│  │  Port 5432   │  │  Port   │  │  Port   │ │
│  │              │  │  6379   │  │  5000   │ │
│  └──────────┘  └──────────┘  └────────┘ │
│       ↓              ↓             ↓      │
│   postgres_data  redis_data   (volume)   │
│                                          │
└─────────────────────────────────────────┘
```

### Health Checks

Each service has automatic health checks:

```yaml
# Postgres
healthcheck:
  test: ["CMD-SHELL", "pg_isready -U admin"]
  interval: 10s
  timeout: 5s
  retries: 5

# Redis
healthcheck:
  test: ["CMD", "redis-cli", "ping"]
  interval: 10s
  timeout: 5s
  retries: 5
```

### Data Persistence

```yaml
volumes: postgres_data:/var/lib/postgresql/data
  redis_data:/data
```

These prevent data loss when containers restart.

---

## 🚀 DEPLOYMENT CHECKLIST

### Development → Production

1. **Environment Variables**

   ```bash
   FLASK_ENV=production
   SECRET_KEY=$(openssl rand -hex 32)
   DATABASE_URL=postgresql://<user>:<password>@<host>/<db>?sslmode=require
   REDIS_URL=redis://prod-redis:6379/0
   ```

2. **HTTPS**

   ```
   SESSION_COOKIE_SECURE=True  # Only send over HTTPS
   ```

3. **Database**
   - Use managed PostgreSQL (AWS RDS, Google Cloud SQL)
   - Enable automated backups
   - Read replicas for scaling

4. **Redis**
   - Use managed Redis (AWS ElastiCache, Heroku Redis)
   - Enable persistence
   - Configure replication

5. **Gunicorn Workers**

   ```bash
   gunicorn --workers 8 --timeout 60 wsgi:app
   ```

6. **Load Balancing**
   - Use Nginx/HAProxy in front
   - Sticky sessions (for Remember Me)
   - SSL termination

7. **Monitoring**
   - Application logs (ELK stack)
   - Error tracking (Sentry)
   - APM (DataDog, New Relic)

---

## 📚 TESTING (When Ready)

### Unit Tests

```python
def test_signup_valid_input():
    result = auth_service.signup('Name', 'email@example.com', 'pass123', 'pass123')
    assert 'user' in result

def test_signup_duplicate_email():
    auth_service.signup(...)  # First
    with pytest.raises(DuplicateError):
        auth_service.signup(...)  # Second
```

### Integration Tests

```python
def test_create_opportunity_flow():
    # Login
    # Create opportunity
    # Verify in database
    # Verify other user can't see it
```

### End-to-End Tests

```python
# Full request/response cycle
POST /api/auth/signup → 201
POST /api/auth/login → 200 + token
POST /api/opportunities → 201 + object
GET /api/opportunities → 200 + list
```

---

## 🔍 TROUBLESHOOTING

### "psycopg2.OperationalError: could not connect to server"

→ PostgreSQL not running or wrong credentials

### "ConnectionRefusedError: redis://localhost:6379"

→ Redis not running

### "401 Unauthorized"

→ Session token missing/expired

### "403 Forbidden"

→ User trying to access another user's data

### "409 Conflict - Email already exists"

→ Signup with existing email

---

## 💡 KEY TAKEAWAYS

1. **Business Logic in Services** - Routes are thin
2. **Filter at Service Level** - Multi-tenant isolation enforced
3. **Redis for Sessions** - Fast, TTL-based expiration
4. **Bcrypt for Passwords** - Slow hashing prevents brute force
5. **Proper Error Handling** - Custom exceptions with status codes
6. **Environment-Based Config** - Same code, different environments
7. **Docker for Consistency** - Works same everywhere
8. **Input Validation First** - Fail fast at route entry

---

**End of Architecture Guide**
