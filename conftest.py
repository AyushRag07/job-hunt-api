from django.contrib.auth import get_user_model
import pytest
from rest_framework.test import APIClient

User = get_user_model()


@pytest.fixture
def api_client():
  """Unauthenticated DRF test client."""
  return APIClient()


@pytest.fixture
def recruiter_user(db):
  """Creates and returns a recruiter user in the test database."""
  return User.objects.create_user(
      username="recruiter1",
      email="recruiter1@example.com",
      password="TestPassword123!",
      role="recruiter",
  )


@pytest.fixture
def applicant_user(db):
  """Creates and returns an applicant user in the test database."""
  return User.objects.create_user(
      username="applicant1",
      email="applicant1@example.com",
      password="TestPassword123!",
      role="applicant",
  )


@pytest.fixture
def recruiter_client(recruiter_user):
  """DRF test client pre-authenticated as a recruiter."""
  client = APIClient()
  client.force_authenticate(user=recruiter_user)
  return client


@pytest.fixture
def applicant_client(applicant_user):
  """DRF test client pre-authenticated as an applicant."""
  client = APIClient()
  client.force_authenticate(user=applicant_user)
  return client

from jobs.models import Job


@pytest.fixture
def other_recruiter_user(db):
  """A second recruiter to test cross-recruiter ownership restrictions."""
  return User.objects.create_user(
      username="recruiter2",
      email="recruiter2@example.com",
      password="TestPassword123!",
      role="recruiter",
  )


@pytest.fixture
def other_recruiter_client(other_recruiter_user):
  """DRF test client authenticated as the second recruiter."""
  client = APIClient()
  client.force_authenticate(user=other_recruiter_user)
  return client


@pytest.fixture
def sample_job(db, recruiter_user):
  """Creates a sample job owned by recruiter_user."""
  return Job.objects.create(
      recruiter=recruiter_user,
      title="Junior Python Backend Developer",
      company="TechCorp",
      location="Bengaluru",
      description="Build REST APIs using Django and DRF.",
      salary="8 LPA",
  )