from app.models import TokenBlocklist
import pytest


def create_and_login_user(client, email="dareen@test.com", password="ValidPass123", name="Dareen"):
    """Helper function to create a user and return their access token"""
    register_data = {
        "name": name,
        "email": email,
        "password": password
    }

    client.post("/auth/register", json=register_data)

    response = client.post(
        "/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    return response.get_json()["access_token"]


# =========================
# REGISTER TESTS
# =========================

def test_register_success(client):
    """Test successful user registration"""
    response = client.post(
        "/auth/register",
        json={
            "name": "Dareen",
            "email": "dareen@test.com",
            "password": "ValidPass123"
        }
    )

    assert response.status_code == 201

    data = response.get_json()

    assert data["name"] == "Dareen"
    assert data["email"] == "dareen@test.com"
    assert "password_hash" not in data  # Security: password should not be returned


def test_register_duplicate_email(client):
    """Test registration with duplicate email"""
    user_data = {
        "name": "Dareen",
        "email": "dareen@test.com",
        "password": "ValidPass123"
    }

    client.post("/auth/register", json=user_data)

    response = client.post("/auth/register", json=user_data)

    assert response.status_code == 409
    assert "already exists" in response.get_json()["message"]


def test_register_missing_password(client):
    """Test registration without password"""
    response = client.post(
        "/auth/register",
        json={
            "name": "Dareen",
            "email": "dareen@test.com"
        }
    )

    assert response.status_code == 422


def test_register_missing_email(client):
    """Test registration without email"""
    response = client.post(
        "/auth/register",
        json={
            "name": "Dareen",
            "password": "ValidPass123"
        }
    )

    assert response.status_code == 422


def test_register_missing_name(client):
    """Test registration without name"""
    response = client.post(
        "/auth/register",
        json={
            "email": "dareen@test.com",
            "password": "ValidPass123"
        }
    )

    assert response.status_code == 422


def test_register_invalid_email(client):
    """Test registration with invalid email format"""
    response = client.post(
        "/auth/register",
        json={
            "name": "Dareen",
            "email": "invalid-email",
            "password": "ValidPass123"
        }
    )

    assert response.status_code == 422


def test_register_password_too_short(client):
    """Test registration with password less than 8 characters"""
    response = client.post(
        "/auth/register",
        json={
            "name": "Dareen",
            "email": "dareen@test.com",
            "password": "short"
        }
    )

    assert response.status_code == 422


def test_register_email_with_whitespace(client):
    """Test that email whitespace is stripped during registration"""
    response = client.post(
        "/auth/register",
        json={
            "name": "Dareen",
            "email": "  dareen@test.com  ",
            "password": "ValidPass123"
        }
    )

    assert response.status_code == 201
    data = response.get_json()
    assert data["email"] == "dareen@test.com"


def test_register_email_case_insensitive(client):
    """Test that email is converted to lowercase"""
    response = client.post(
        "/auth/register",
        json={
            "name": "Dareen",
            "email": "DAREEN@TEST.COM",
            "password": "ValidPass123"
        }
    )

    assert response.status_code == 201
    data = response.get_json()
    assert data["email"] == "dareen@test.com"


def test_register_name_with_whitespace(client):
    """Test that name whitespace is stripped"""
    response = client.post(
        "/auth/register",
        json={
            "name": "  Dareen  ",
            "email": "dareen@test.com",
            "password": "ValidPass123"
        }
    )

    assert response.status_code == 201
    data = response.get_json()
    assert data["name"] == "Dareen"


# =========================
# LOGIN TESTS
# =========================

def test_login_success(client):
    """Test successful login"""
    register_data = {
        "name": "Dareen",
        "email": "dareen@test.com",
        "password": "ValidPass123"
    }

    client.post("/auth/register", json=register_data)

    response = client.post(
        "/auth/login",
        json={
            "email": "dareen@test.com",
            "password": "ValidPass123"
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert "access_token" in data
    assert isinstance(data["access_token"], str)
    assert "user" in data
    assert data["user"]["email"] == "dareen@test.com"
    assert data["user"]["name"] == "Dareen"
    assert data["user"]["id"] is not None


def test_login_response_structure(client):
    """Test that login response has correct structure"""
    register_data = {
        "name": "Dareen",
        "email": "dareen@test.com",
        "password": "ValidPass123"
    }
    client.post("/auth/register", json=register_data)

    response = client.post(
        "/auth/login",
        json={
            "email": "dareen@test.com",
            "password": "ValidPass123"
        }
    )

    data = response.get_json()

    # Verify response structure
    assert "access_token" in data
    assert "user" in data
    assert isinstance(data["user"], dict)
    assert data["user"]["id"] is not None
    assert data["user"]["email"] == "dareen@test.com"
    assert data["user"]["name"] == "Dareen"
    assert "password_hash" not in data["user"]  # Security check


def test_login_wrong_password(client):
    """Test login with incorrect password"""
    register_data = {
        "name": "Dareen",
        "email": "dareen@test.com",
        "password": "ValidPass123"
    }

    client.post("/auth/register", json=register_data)

    response = client.post(
        "/auth/login",
        json={
            "email": "dareen@test.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401
    assert "Invalid credentials" in response.get_json()["message"]


def test_login_nonexistent_user(client):
    """Test login with non-existent email"""
    response = client.post(
        "/auth/login",
        json={
            "email": "nonexistent@test.com",
            "password": "ValidPass123"
        }
    )

    assert response.status_code == 401
    assert "Invalid credentials" in response.get_json()["message"]


def test_login_missing_email(client):
    """Test login without email"""
    response = client.post(
        "/auth/login",
        json={
            "password": "ValidPass123"
        }
    )

    assert response.status_code == 422


def test_login_missing_password(client):
    """Test login without password"""
    response = client.post(
        "/auth/login",
        json={
            "email": "dareen@test.com"
        }
    )

    assert response.status_code == 422


def test_login_invalid_email_format(client):
    """Test login with invalid email format"""
    response = client.post(
        "/auth/login",
        json={
            "email": "invalid-email",
            "password": "ValidPass123"
        }
    )

    assert response.status_code == 422


def test_login_email_case_insensitive(client):
    """Test that email login is case-insensitive"""
    register_data = {
        "name": "Dareen",
        "email": "dareen@test.com",
        "password": "ValidPass123"
    }
    client.post("/auth/register", json=register_data)

    response = client.post(
        "/auth/login",
        json={
            "email": "DAREEN@TEST.COM",  # Different case
            "password": "ValidPass123"
        }
    )

    assert response.status_code == 200
    data = response.get_json()
    assert "access_token" in data
    assert data["user"]["email"] == "dareen@test.com"


def test_login_email_with_whitespace(client):
    """Test that email whitespace is handled during login"""
    register_data = {
        "name": "Dareen",
        "email": "dareen@test.com",
        "password": "ValidPass123"
    }
    client.post("/auth/register", json=register_data)

    response = client.post(
        "/auth/login",
        json={
            "email": "  dareen@test.com  ",
            "password": "ValidPass123"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.get_json()


# =========================
# /ME TESTS
# =========================

def test_me_without_token(client):
    """Test /me endpoint without authentication token"""
    response = client.get("/auth/me")

    assert response.status_code == 401


def test_me_success(client):
    """Test successful /me endpoint call"""
    token = create_and_login_user(client)

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["email"] == "dareen@test.com"
    assert data["name"] == "Dareen"
    assert data["id"] is not None
    assert "total_interviews" in data
    assert "joined_at" in data


def test_me_with_invalid_token(client):
    """Test /me endpoint with invalid token"""
    response = client.get(
        "/auth/me",
        headers={
            "Authorization": "Bearer invalid_token_here"
        }
    )

    assert response.status_code == 422


def test_me_returns_user_data(client):
    """Test that /me returns all user fields"""
    token = create_and_login_user(client)

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    data = response.get_json()

    # Verify all expected fields are present
    assert "id" in data
    assert "name" in data
    assert "email" in data
    assert "experience_level" in data
    assert "total_interviews" in data
    assert "joined_at" in data


# =========================
# PROFILE TESTS
# =========================

def test_profile_update(client):
    """Test successful profile update"""
    token = create_and_login_user(client)

    response = client.patch(
        "/auth/profile",
        json={
            "name": "Updated Name"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["name"] == "Updated Name"


def test_profile_update_experience_level(client):
    """Test profile update with experience level"""
    token = create_and_login_user(client)

    response = client.patch(
        "/auth/profile",
        json={
            "experience_level": "Senior"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["experience_level"] == "Senior"


def test_profile_update_multiple_fields(client):
    """Test profile update with multiple fields"""
    token = create_and_login_user(client)

    response = client.patch(
        "/auth/profile",
        json={
            "name": "New Name",
            "experience_level": "Mid"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["name"] == "New Name"
    assert data["experience_level"] == "Mid"


def test_profile_invalid_experience_level(client):
    """Test profile update with invalid experience level"""
    token = create_and_login_user(client)

    response = client.patch(
        "/auth/profile",
        json={
            "experience_level": "InvalidLevel"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 422


def test_profile_without_token(client):
    """Test profile update without authentication"""
    response = client.patch(
        "/auth/profile",
        json={
            "name": "Updated Name"
        }
    )

    assert response.status_code == 401


def test_profile_with_invalid_token(client):
    """Test profile update with invalid token"""
    response = client.patch(
        "/auth/profile",
        json={
            "name": "Updated Name"
        },
        headers={
            "Authorization": "Bearer invalid_token"
        }
    )

    assert response.status_code == 422


def test_profile_preserves_other_fields(client):
    """Test that profile update preserves other user fields"""
    token = create_and_login_user(client, name="Original Name")

    # Update only experience level
    response = client.patch(
        "/auth/profile",
        json={
            "experience_level": "Senior"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    data = response.get_json()
    assert data["name"] == "Original Name"  # Name should remain unchanged
    assert data["email"] == "dareen@test.com"  # Email should remain unchanged


def test_profile_with_empty_update(client):
    """Test profile update with empty data"""
    token = create_and_login_user(client)

    response = client.patch(
        "/auth/profile",
        json={},
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200


# =========================
# LOGOUT TESTS
# =========================

def test_logout_success(client):
    """Test successful logout"""
    token = create_and_login_user(client)

    response = client.post(
        "/auth/logout",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["message"] == "Successfully logged out"


def test_logout_without_token(client):
    """Test logout without authentication token"""
    response = client.post("/auth/logout")

    assert response.status_code == 401


def test_logout_with_invalid_token(client):
    """Test logout with invalid token"""
    response = client.post(
        "/auth/logout",
        headers={
            "Authorization": "Bearer invalid_token"
        }
    )

    assert response.status_code == 422


def test_logout_invalidates_token(client):
    """Test that token is invalidated after logout"""
    token = create_and_login_user(client)

    # Logout
    logout_response = client.post(
        "/auth/logout",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )
    assert logout_response.status_code == 200

    # Try to use token after logout - should fail
    me_response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )
    assert me_response.status_code == 401


def test_logout_twice(client):
    """Test logging out twice with same token"""
    token = create_and_login_user(client)

    # First logout
    response1 = client.post(
        "/auth/logout",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )
    assert response1.status_code == 200

    # Second logout with same token should fail (token already blacklisted)
    response2 = client.post(
        "/auth/logout",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )
    assert response2.status_code == 401


# =========================
# INTEGRATION TESTS
# =========================

def test_auth_flow_complete(client):
    """Test complete authentication flow"""
    # Register
    register_response = client.post(
        "/auth/register",
        json={
            "name": "Integration Test User",
            "email": "integration@test.com",
            "password": "IntegrationPass123"
        }
    )
    assert register_response.status_code == 201

    # Login
    login_response = client.post(
        "/auth/login",
        json={
            "email": "integration@test.com",
            "password": "IntegrationPass123"
        }
    )
    assert login_response.status_code == 200
    token = login_response.get_json()["access_token"]

    # Get profile
    me_response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )
    assert me_response.status_code == 200
    assert me_response.get_json()["email"] == "integration@test.com"

    # Update profile
    update_response = client.patch(
        "/auth/profile",
        json={
            "name": "Updated Integration User",
            "experience_level": "Senior"
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )
    assert update_response.status_code == 200

    # Verify update
    me_response2 = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )
    assert me_response2.get_json()["name"] == "Updated Integration User"

    # Logout
    logout_response = client.post(
        "/auth/logout",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )
    assert logout_response.status_code == 200

    # Verify token is invalid
    final_me_response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )
    assert final_me_response.status_code == 401


def test_multiple_users_isolation(client):
    """Test that multiple users are properly isolated"""
    # Create first user
    token1 = create_and_login_user(
        client, 
        email="user1@test.com", 
        password="User1Pass123",
        name="User One"
    )

    # Create second user
    token2 = create_and_login_user(
        client, 
        email="user2@test.com", 
        password="User2Pass123",
        name="User Two"
    )

    # Get profile for user 1
    me1 = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token1}"}
    ).get_json()

    # Get profile for user 2
    me2 = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token2}"}
    ).get_json()

    # Verify isolation
    assert me1["email"] == "user1@test.com"
    assert me2["email"] == "user2@test.com"
    assert me1["name"] == "User One"
    assert me2["name"] == "User Two"

    # Update user 1's profile
    client.patch(
        "/auth/profile",
        json={"name": "Updated User One"},
        headers={"Authorization": f"Bearer {token1}"}
    )

    # Verify user 2's profile unchanged
    me2_updated = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token2}"}
    ).get_json()

    assert me2_updated["name"] == "User Two"
