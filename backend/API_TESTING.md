# API Testing Guide - Qatar Foundation Admin Portal

This guide provides example API calls for testing all endpoints using curl, Postman, or JavaScript fetch.

## 🏁 Start the Backend

```bash
docker-compose up -d
# Wait for all services to be healthy (~30s)

# Verify
curl http://localhost:5050/api/health
# Response: {"success": true, "status": "healthy"}
```

## 📝 Authentication Tests

### 1️⃣ Sign Up (Create Account)

**Request:**

```bash
curl -X POST http://localhost:5050/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "fullname": "Ahmed Al-Kaabi",
    "email": "ahmed@qf.org.qa",
    "password": "SecurePassword123",
    "confirm_password": "SecurePassword123"
  }'
```

**Success Response (201):**

```json
{
  "success": true,
  "message": "Account created successfully",
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "fullname": "Ahmed Al-Kaabi",
    "email": "ahmed@qf.org.qa"
  }
}
```

**Error - Weak Password:**

```bash
curl -X POST http://localhost:5050/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "fullname": "Name",
    "email": "user@example.com",
    "password": "weak",
    "confirm_password": "weak"
  }'
```

**Error Response (400):**

```json
{
  "success": false,
  "error": "VALIDATION_ERROR",
  "message": "Password must be at least 8 characters long",
  "field": "password"
}
```

**Error - Duplicate Email:**

```bash
# Sign up again with same email
curl -X POST http://localhost:5050/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "fullname": "Another Name",
    "email": "ahmed@qf.org.qa",
    "password": "Password123",
    "confirm_password": "Password123"
  }'
```

**Error Response (409):**

```json
{
  "success": false,
  "error": "DUPLICATE_ERROR",
  "message": "An account with email 'ahmed@qf.org.qa' already exists"
}
```

---

### 2️⃣ Login (Get Session)

**Request:**

```bash
curl -X POST http://localhost:5050/api/auth/login \
  -H "Content-Type: application/json" \
  -c cookies.txt \
  -d '{
    "email": "ahmed@qf.org.qa",
    "password": "SecurePassword123",
    "remember_me": false
  }'
```

**Success Response (200):**

```json
{
  "success": true,
  "message": "Logged in successfully",
  "session_token": "eJ2NkFxL8...truncated...",
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "fullname": "Ahmed Al-Kaabi",
    "email": "ahmed@qf.org.qa"
  }
}
```

**With Remember Me (30 days):**

```bash
curl -X POST http://localhost:5050/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "ahmed@qf.org.qa",
    "password": "SecurePassword123",
    "remember_me": true
  }'
```

**Error - Wrong Password:**

```bash
curl -X POST http://localhost:5050/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "ahmed@qf.org.qa",
    "password": "WrongPassword",
    "remember_me": false
  }'
```

**Error Response (401):**

```json
{
  "success": false,
  "error": "AUTHENTICATION_ERROR",
  "message": "Invalid email or password"
}
```

---

### 3️⃣ Get Current User

**Request (using Authorization header):**

```bash
SESSION_TOKEN="eJ2NkFxL8...from_login..."

curl -X GET http://localhost:5050/api/auth/me \
  -H "Authorization: Bearer $SESSION_TOKEN"
```

**Request (using cookie):**

```bash
curl -X GET http://localhost:5050/api/auth/me \
  -b cookies.txt
```

**Success Response (200):**

```json
{
  "success": true,
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "ahmed@qf.org.qa",
    "fullname": "Ahmed Al-Kaabi"
  }
}
```

**Error - No Session:**

```bash
curl -X GET http://localhost:5050/api/auth/me
```

**Error Response (401):**

```json
{
  "success": false,
  "error": "AUTHENTICATION_ERROR",
  "message": "Session token required. Please log in"
}
```

---

### 4️⃣ Forgot Password

**Request:**

```bash
curl -X POST http://localhost:5050/api/auth/forgot-password \
  -H "Content-Type: application/json" \
  -d '{
    "email": "ahmed@qf.org.qa"
  }'
```

**Response (always same - privacy):**

```json
{
  "success": true,
  "message": "If an account with that email exists, a password reset link has been sent"
}
```

**Response for non-existent email (same!):**

```bash
curl -X POST http://localhost:5050/api/auth/forgot-password \
  -H "Content-Type: application/json" \
  -d '{
    "email": "nonexistent@example.com"
  }'
```

```json
{
  "success": true,
  "message": "If an account with that email exists, a password reset link has been sent"
}
```

💡 **Note:** Internally, we generate a reset token and store it in Redis. The app logs a copyable debug URL in this format:

```text
http://127.0.0.1:5050/api/auth/debug/reset-token-status?token=<reset_token>
```

Check logs to capture the token/debug URL:

```bash
docker-compose logs app | grep "debug/reset-token-status"
```

You can also call the debug endpoint directly:

```bash
curl -X GET "http://127.0.0.1:5050/api/auth/debug/reset-token-status?token=<reset_token>"
```

Sample response:

```json
{
  "success": true,
  "exists": false,
  "expired": true,
  "has_expiry": false,
  "ttl_seconds": -2,
  "redis_key": "reset_token:<reset_token>",
  "token": "<reset_token>"
}
```

TTL interpretation:

- `ttl_seconds > 0` => active token
- `ttl_seconds = -2` => expired/not found
- `ttl_seconds = -1` => found but no expiry (unexpected for this flow)

Troubleshooting 404 on debug endpoint:

- Use exact path: `/api/auth/debug/reset-token-status` (not `/api/auth/debug/reset-password`)
- Make sure backend is running on the same host/port
- Endpoint is debug-only and returns 404 if app is not in debug mode

---

### 5️⃣ Reset Password

**First, get a reset token (from logs or simulate):**

```bash
# This is normally in an email link in production
# For testing, create one manually or check Redis
```

**Request:**

```bash
RESET_TOKEN="abc123def456..."

curl -X POST http://localhost:5050/api/auth/reset-password \
  -H "Content-Type: application/json" \
  -d '{
    "reset_token": "'$RESET_TOKEN'",
    "new_password": "NewPassword456",
    "confirm_password": "NewPassword456"
  }'
```

**Success Response (200):**

```json
{
  "success": true,
  "message": "Password reset successfully. Please log in with your new password"
}
```

**Error - Expired Token:**

```bash
curl -X POST http://localhost:5050/api/auth/reset-password \
  -H "Content-Type: application/json" \
  -d '{
    "reset_token": "expired_or_invalid_token",
    "new_password": "NewPassword456",
    "confirm_password": "NewPassword456"
  }'
```

**Error Response (401):**

```json
{
  "success": false,
  "error": "AUTHENTICATION_ERROR",
  "message": "Invalid or expired reset token"
}
```

---

### 6️⃣ Logout

**Request:**

```bash
SESSION_TOKEN="eJ2NkFxL8..."

curl -X POST http://localhost:5050/api/auth/logout \
  -H "Authorization: Bearer $SESSION_TOKEN"
```

**Success Response (200):**

```json
{
  "success": true,
  "message": "Logged out successfully"
}
```

---

## 🎯 Opportunity Management Tests

All opportunity endpoints require authentication.

### 7️⃣ Create Opportunity

**Request:**

```bash
SESSION_TOKEN="eJ2NkFxL8..."

curl -X POST http://localhost:5050/api/opportunities \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $SESSION_TOKEN" \
  -d '{
    "name": "Full Stack Developer Internship",
    "category": "Technology",
    "duration": "3 months",
    "start_date": "2025-05-01",
    "description": "Work on modern web applications using React and Python. Build scalable APIs and responsive UIs.",
    "skills": "Python, React, PostgreSQL, Docker",
    "future_opportunities": "Potential for full-time position after successful completion",
    "max_applicants": 5
  }'
```

**Success Response (201):**

```json
{
  "success": true,
  "message": "Opportunity created successfully",
  "opportunity": {
    "id": "550e8400-e29b-41d4-a716-446655440001",
    "name": "Full Stack Developer Internship",
    "category": "Technology",
    "duration": "3 months",
    "start_date": "2025-05-01",
    "description": "Work on modern web applications...",
    "skills": "Python, React, PostgreSQL, Docker",
    "future_opportunities": "Potential for full-time...",
    "max_applicants": 5,
    "created_at": "2025-04-20T10:30:00",
    "updated_at": "2025-04-20T10:30:00"
  }
}
```

**Error - Missing Required Field:**

```bash
curl -X POST http://localhost:5050/api/opportunities \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $SESSION_TOKEN" \
  -d '{
    "name": "Internship"
    # Missing other required fields
  }'
```

**Error Response (400):**

```json
{
  "success": false,
  "error": "VALIDATION_ERROR",
  "message": "category is required",
  "field": "category"
}
```

**Error - Invalid Category:**

```bash
curl -X POST http://localhost:5050/api/opportunities \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $SESSION_TOKEN" \
  -d '{
    "name": "Opportunity",
    "category": "InvalidCategory",
    ...
  }'
```

**Error Response (400):**

```json
{
  "success": false,
  "error": "VALIDATION_ERROR",
  "message": "Invalid category. Must be one of: Technology, Business, Design, Marketing, Data Science, Other",
  "field": "category"
}
```

---

### 8️⃣ Get All Opportunities (User's)

**Request:**

```bash
SESSION_TOKEN="eJ2NkFxL8..."

curl -X GET http://localhost:5050/api/opportunities \
  -H "Authorization: Bearer $SESSION_TOKEN"
```

**Success Response (200):**

```json
{
  "success": true,
  "opportunities": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "name": "Full Stack Developer",
      "category": "Technology",
      "duration": "3 months",
      "start_date": "2025-05-01",
      "description": "...",
      "skills": "Python, React, PostgreSQL, Docker",
      "future_opportunities": "...",
      "max_applicants": 5,
      "created_at": "2025-04-20T10:30:00",
      "updated_at": "2025-04-20T10:30:00"
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440002",
      "name": "Data Science Internship",
      "category": "Data Science",
      ...
    }
  ],
  "total": 2
}
```

**Empty (No Opportunities Yet):**

```json
{
  "success": true,
  "opportunities": [],
  "total": 0
}
```

---

### 9️⃣ Get Opportunity Cards (For UI List)

**Request:**

```bash
curl -X GET http://localhost:5050/api/opportunities/cards \
  -H "Authorization: Bearer $SESSION_TOKEN"
```

**Response (Compact Format):**

```json
{
  "success": true,
  "opportunities": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "name": "Full Stack Developer",
      "category": "Technology",
      "duration": "3 months",
      "start_date": "2025-05-01",
      "description": "Work on modern web applications..."
    }
  ],
  "total": 1
}
```

---

### 🔟 Get Single Opportunity Details

**Request:**

```bash
OPP_ID="550e8400-e29b-41d4-a716-446655440001"

curl -X GET "http://localhost:5050/api/opportunities/$OPP_ID" \
  -H "Authorization: Bearer $SESSION_TOKEN"
```

**Success Response (200):**

```json
{
  "success": true,
  "opportunity": {
    "id": "550e8400-e29b-41d4-a716-446655440001",
    "name": "Full Stack Developer Internship",
    "category": "Technology",
    "duration": "3 months",
    "start_date": "2025-05-01",
    "description": "Work on modern web applications...",
    "skills": "Python, React, PostgreSQL, Docker",
    "future_opportunities": "Potential for full-time position",
    "max_applicants": 5,
    "created_at": "2025-04-20T10:30:00",
    "updated_at": "2025-04-20T10:30:00"
  }
}
```

**Error - Not Found:**

```bash
curl -X GET "http://localhost:5050/api/opportunities/nonexistent-id" \
  -H "Authorization: Bearer $SESSION_TOKEN"
```

**Error Response (404):**

```json
{
  "success": false,
  "error": "NOT_FOUND",
  "message": "Opportunity not found"
}
```

---

### 1️⃣1️⃣ Update Opportunity

**Request:**

```bash
OPP_ID="550e8400-e29b-41d4-a716-446655440001"

curl -X PUT "http://localhost:5050/api/opportunities/$OPP_ID" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $SESSION_TOKEN" \
  -d '{
    "name": "Senior Full Stack Developer Internship",
    "category": "Technology",
    "duration": "4 months",
    "start_date": "2025-06-01",
    "description": "Advanced full stack development project",
    "skills": "Python, React, PostgreSQL, Docker, Kubernetes",
    "future_opportunities": "High chance of conversion to full-time",
    "max_applicants": 3
  }'
```

**Success Response (200):**

```json
{
  "success": true,
  "message": "Opportunity updated successfully",
  "opportunity": {
    "id": "550e8400-e29b-41d4-a716-446655440001",
    "name": "Senior Full Stack Developer Internship",
    "category": "Technology",
    "duration": "4 months",
    "start_date": "2025-06-01",
    "description": "Advanced full stack development project",
    "skills": "Python, React, PostgreSQL, Docker, Kubernetes",
    "future_opportunities": "High chance of conversion to full-time",
    "max_applicants": 3,
    "created_at": "2025-04-20T10:30:00",
    "updated_at": "2025-04-20T11:45:00"
  }
}
```

**Error - Not Owner (403 Forbidden):**

```bash
# User B tries to edit User A's opportunity
# (Simulate by creating opportunity as User A, then logging in as User B)
```

**Error Response (403):**

```json
{
  "success": false,
  "error": "AUTHORIZATION_ERROR",
  "message": "You do not have permission to edit this opportunity"
}
```

---

### 1️⃣2️⃣ Delete Opportunity

**Request:**

```bash
OPP_ID="550e8400-e29b-41d4-a716-446655440001"

curl -X DELETE "http://localhost:5050/api/opportunities/$OPP_ID" \
  -H "Authorization: Bearer $SESSION_TOKEN"
```

**Success Response (200):**

```json
{
  "success": true,
  "message": "Opportunity deleted successfully"
}
```

**Verify Deleted (should return 404):**

```bash
curl -X GET "http://localhost:5050/api/opportunities/$OPP_ID" \
  -H "Authorization: Bearer $SESSION_TOKEN"
```

---

## 🧪 Multi-Tenant Isolation Test

**Verify User A cannot see User B's opportunities:**

```bash
# 1. Create User A
curl -X POST http://localhost:5050/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "fullname": "User A",
    "email": "usera@example.com",
    "password": "Password123",
    "confirm_password": "Password123"
  }'

# 2. Login as User A, get token
TOKENA=$(curl -s -X POST http://localhost:5050/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "usera@example.com",
    "password": "Password123",
    "remember_me": false
  }' | jq -r '.session_token')

# 3. Create opportunity as User A
OPPA=$(curl -s -X POST http://localhost:5050/api/opportunities \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKENA" \
  -d '{
    "name": "User A Opportunity",
    "category": "Technology",
    "duration": "3 months",
    "start_date": "2025-05-01",
    "description": "For User A only",
    "skills": "Python",
    "future_opportunities": "Great",
    "max_applicants": 5
  }' | jq -r '.opportunity.id')

echo "User A's opportunity: $OPPA"

# 4. Create User B
curl -X POST http://localhost:5050/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "fullname": "User B",
    "email": "userb@example.com",
    "password": "Password123",
    "confirm_password": "Password123"
  }'

# 5. Login as User B
TOKENB=$(curl -s -X POST http://localhost:5050/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "userb@example.com",
    "password": "Password123",
    "remember_me": false
  }' | jq -r '.session_token')

# 6. User B tries to view User A's opportunity
curl -X GET "http://localhost:5050/api/opportunities/$OPPA" \
  -H "Authorization: Bearer $TOKENB"

# Expected: 403 Forbidden (or 404 if you hide the fact)
```

---

## 📊 Example Scenarios

### Scenario 1: Complete Flow

```bash
#!/bin/bash

# Signup
echo "=== SIGNUP ==="
curl -X POST http://localhost:5050/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "fullname": "Ahmed Al-Kaabi",
    "email": "ahmed@qf.org.qa",
    "password": "SecurePassword123",
    "confirm_password": "SecurePassword123"
  }' | jq .

# Login
echo -e "\n=== LOGIN ==="
TOKEN=$(curl -s -X POST http://localhost:5050/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "ahmed@qf.org.qa",
    "password": "SecurePassword123",
    "remember_me": false
  }' | jq -r '.session_token')

echo "Token: $TOKEN"

# Get profile
echo -e "\n=== GET PROFILE ==="
curl -X GET http://localhost:5050/api/auth/me \
  -H "Authorization: Bearer $TOKEN" | jq .

# Create opportunity
echo -e "\n=== CREATE OPPORTUNITY ==="
OPP_ID=$(curl -s -X POST http://localhost:5050/api/opportunities \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "Data Science Internship",
    "category": "Data Science",
    "duration": "6 weeks",
    "start_date": "2025-06-15",
    "description": "Work with big data and ML",
    "skills": "Python, TensorFlow, SQL",
    "future_opportunities": "Full-time data scientist role"
  }' | jq -r '.opportunity.id')

echo "Created opportunity: $OPP_ID"

# List opportunities
echo -e "\n=== LIST OPPORTUNITIES ==="
curl -X GET http://localhost:5050/api/opportunities \
  -H "Authorization: Bearer $TOKEN" | jq .

# Get details
echo -e "\n=== GET DETAILS ==="
curl -X GET "http://localhost:5050/api/opportunities/$OPP_ID" \
  -H "Authorization: Bearer $TOKEN" | jq .

# Update
echo -e "\n=== UPDATE ==="
curl -X PUT "http://localhost:5050/api/opportunities/$OPP_ID" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "Senior Data Science Internship",
    "category": "Data Science",
    "duration": "3 months",
    "start_date": "2025-06-01",
    "description": "Advanced ML and AI projects",
    "skills": "Python, TensorFlow, PyTorch, SQL",
    "future_opportunities": "Senior data scientist role"
  }' | jq .

# Delete
echo -e "\n=== DELETE ==="
curl -X DELETE "http://localhost:5050/api/opportunities/$OPP_ID" \
  -H "Authorization: Bearer $TOKEN" | jq .

# Logout
echo -e "\n=== LOGOUT ==="
curl -X POST http://localhost:5050/api/auth/logout \
  -H "Authorization: Bearer $TOKEN" | jq .
```

Save this as `test.sh` and run:

```bash
chmod +x test.sh
./test.sh
```

---

## 🔧 Postman Collection

Import this into Postman to test all endpoints:

```json
{
  "info": {
    "name": "Qatar Admin Portal API",
    "version": "1.0"
  },
  "item": [
    {
      "name": "Auth",
      "item": [
        {
          "name": "Signup",
          "request": {
            "method": "POST",
            "url": "{{baseUrl}}/api/auth/signup",
            "body": {
              "mode": "raw",
              "raw": "{\"fullname\": \"Name\", \"email\": \"user@example.com\", \"password\": \"Pass123\", \"confirm_password\": \"Pass123\"}"
            }
          }
        }
      ]
    }
  ],
  "variable": [
    {
      "key": "baseUrl",
      "value": "http://localhost:5050"
    },
    {
      "key": "token",
      "value": ""
    }
  ]
}
```

---

**Happy Testing! 🎉**
