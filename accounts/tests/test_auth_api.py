from django.contrib.auth import get_user_model
import pytest

User = get_user_model()

REGISTER_URL = "/api/register/"
LOGIN_URL = "/api/login/"


# -------------------------
# Registration Tests
# -------------------------


@pytest.mark.django_db
def test_register_recruiter_success(api_client):
  """Valid registration creates a recruiter, hashes password, and returns JWT tokens."""
  payload = {
      "username": "new_recruiter",
      "email": "recruiter@company.com",
      "password": "Password123!",
      "role": "recruiter",
  }
  response = api_client.post(REGISTER_URL, payload, format="json")

  assert response.status_code == 201
  assert response.data["data"]["user"]["username"] == "new_recruiter"
  assert response.data["data"]["user"]["role"] == "recruiter"
  assert "access" in response.data["data"]["tokens"]
  assert "refresh" in response.data["data"]["tokens"]

  # Verify password is hashed in DB and never returned in response
  assert "password" not in response.data["data"]["user"]
  user = User.objects.get(username="new_recruiter")
  assert user.check_password("Password123!") is True


@pytest.mark.django_db
def test_register_applicant_success(api_client):
  """Valid registration creates an applicant user."""
  payload = {
      "username": "new_applicant",
      "email": "applicant@gmail.com",
      "password": "Password123!",
      "role": "applicant",
  }
  response = api_client.post(REGISTER_URL, payload, format="json")

  assert response.status_code == 201
  assert response.data["data"]["user"]["role"] == "applicant"


@pytest.mark.django_db
def test_register_duplicate_username_fails(api_client, recruiter_user):
  """Registering with an existing username returns 400."""
  payload = {
      "username": recruiter_user.username,  # Already exists from conftest fixture
      "email": "unique@example.com",
      "password": "Password123!",
      "role": "applicant",
  }
  response = api_client.post(REGISTER_URL, payload, format="json")

  assert response.status_code == 400
  assert "username" in response.data["errors"]


@pytest.mark.django_db
def test_register_duplicate_email_fails(api_client, applicant_user):
  """Registering with an existing email returns 400."""
  payload = {
      "username": "unique_user",
      "email": applicant_user.email,  # Already exists from conftest fixture
      "password": "Password123!",
      "role": "applicant",
  }
  response = api_client.post(REGISTER_URL, payload, format="json")

  assert response.status_code == 400
  assert "email" in response.data["errors"]


@pytest.mark.django_db
@pytest.mark.parametrize(
    "invalid_field,payload",
    [
        (
            "password",
            {
                "username": "u1",
                "email": "u1@test.com",
                "password": "123",
                "role": "applicant",
            },
        ),
        (
            "role",
            {
                "username": "u2",
                "email": "u2@test.com",
                "password": "Password123",
                "role": "superuser",
            },
        ),
    ],
)
def test_register_validation_errors(api_client, invalid_field, payload):
  """Short passwords (<6 chars) and invalid roles return 400."""
  response = api_client.post(REGISTER_URL, payload, format="json")

  assert response.status_code == 400
  assert invalid_field in response.data["errors"]


# -------------------------
# Login Tests
# -------------------------


@pytest.mark.django_db
def test_login_success_returns_jwt_tokens(api_client, recruiter_user):
  """Valid credentials return 200 with user info and access/refresh tokens."""
  payload = {
      "username": recruiter_user.username,
      "password": "TestPassword123!",
  }
  response = api_client.post(LOGIN_URL, payload, format="json")

  assert response.status_code == 200
  assert response.data["data"]["user"]["username"] == recruiter_user.username
  assert response.data["data"]["user"]["role"] == "recruiter"
  assert "access" in response.data["data"]["tokens"]
  assert "refresh" in response.data["data"]["tokens"]


@pytest.mark.django_db
def test_login_wrong_password_returns_400(api_client, applicant_user):
  """Wrong password returns 400 (matching LoginSerializer + error_response)."""
  payload = {
      "username": applicant_user.username,
      "password": "WrongPassword999!",
  }
  response = api_client.post(LOGIN_URL, payload, format="json")

  assert response.status_code == 400


@pytest.mark.django_db
def test_login_nonexistent_user_returns_400(api_client):
  """Non-existent username returns 400."""
  payload = {
      "username": "ghost_user",
      "password": "Password123!",
  }
  response = api_client.post(LOGIN_URL, payload, format="json")

  assert response.status_code == 400