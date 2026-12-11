from django.urls import reverse
from jobs.models import Job
import pytest

# -------------------------
# List & Retrieve Jobs (Public)
# -------------------------


@pytest.mark.django_db
def test_list_jobs_public_access(api_client, sample_job):
  """Unauthenticated users can list all jobs."""
  response = api_client.get(reverse("list_jobs"))

  assert response.status_code == 200
  assert len(response.data["data"]) == 1
  assert response.data["data"][0]["title"] == sample_job.title


@pytest.mark.django_db
def test_job_detail_success_and_404(api_client, sample_job):
  """Public users can fetch an existing job and get 404 for missing IDs."""
  res_ok = api_client.get(reverse("job_detail", args=[sample_job.id]))
  assert res_ok.status_code == 200
  assert res_ok.data["data"]["company"] == "TechCorp"

  res_404 = api_client.get(reverse("job_detail", args=[9999]))
  assert res_404.status_code == 404


# -------------------------
# Create Job (Recruiter Only)
# -------------------------


@pytest.mark.django_db
def test_recruiter_can_create_job(recruiter_client, recruiter_user):
  """Authenticated recruiter can create a job and is assigned as owner."""
  payload = {
      "title": "Django Developer",
      "company": "Acme Labs",
      "location": "Remote",
      "description": "API development",
      "salary": "10 LPA",
  }
  response = recruiter_client.post(reverse("create_job"), payload, format="json")

  assert response.status_code == 201
  assert response.data["data"]["recruiter_username"] == recruiter_user.username
  assert Job.objects.count() == 1


@pytest.mark.django_db
def test_applicant_cannot_create_job(applicant_client):
  """Applicants receive 403 Forbidden when attempting to post a job."""
  payload = {
      "title": "Hacker Job",
      "company": "FakeCo",
      "location": "Remote",
      "description": "Should fail",
  }
  response = applicant_client.post(reverse("create_job"), payload, format="json")

  assert response.status_code == 403
  assert Job.objects.count() == 0


@pytest.mark.django_db
def test_unauthenticated_cannot_create_job(api_client):
  """Unauthenticated requests receive 401 Unauthorized."""
  response = api_client.post(reverse("create_job"), {}, format="json")
  assert response.status_code == 401


@pytest.mark.django_db
def test_create_job_missing_required_fields_returns_400(recruiter_client):
  """Missing required fields like title/description returns 400."""
  response = recruiter_client.post(
      reverse("create_job"), {"title": "Incomplete"}, format="json"
  )
  assert response.status_code == 400


# -------------------------
# Update & Delete Job (Owner Recruiter Only)
# -------------------------


@pytest.mark.django_db
def test_owner_recruiter_can_update_job(recruiter_client, sample_job):
  """Job owner can partially update their own job."""
  url = reverse("update_job", args=[sample_job.id])
  response = recruiter_client.put(url, {"salary": "12 LPA"}, format="json")

  assert response.status_code == 200
  sample_job.refresh_from_db()
  assert sample_job.salary == "12 LPA"


@pytest.mark.django_db
def test_other_recruiter_cannot_update_job(other_recruiter_client, sample_job):
  """A different recruiter cannot update someone else's job (403)."""
  url = reverse("update_job", args=[sample_job.id])
  response = other_recruiter_client.put(
      url, {"title": "Hijacked Title"}, format="json"
  )

  assert response.status_code == 403
  sample_job.refresh_from_db()
  assert sample_job.title == "Junior Python Backend Developer"


@pytest.mark.django_db
def test_other_recruiter_cannot_delete_job(other_recruiter_client, sample_job):
  """A different recruiter cannot delete someone else's job (403)."""
  url = reverse("delete_job", args=[sample_job.id])
  response = other_recruiter_client.delete(url)

  assert response.status_code == 403
  assert Job.objects.filter(id=sample_job.id).exists() is True


@pytest.mark.django_db
def test_owner_recruiter_can_delete_job(recruiter_client, sample_job):
  """Job owner can delete their own job."""
  url = reverse("delete_job", args=[sample_job.id])
  response = recruiter_client.delete(url)

  assert response.status_code == 200
  assert Job.objects.filter(id=sample_job.id).exists() is False