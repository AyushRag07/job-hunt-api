from django.urls import reverse
from jobs.models import Application
import pytest

VALID_APP_PAYLOAD = {
    "full_name": "Ayush Rag",
    "email": "ayush@example.com",
    "phone": "9876543210",
    "location": "Bengaluru",
    "experience_years": 1,
    "skills": "Python, Django, DRF, SQL",
    "cover_letter": "Excited to contribute to your backend team.",
}


# -------------------------
# Apply to Job & Duplicate Prevention
# -------------------------


@pytest.mark.django_db
def test_applicant_can_apply_to_job(
    applicant_client, applicant_user, sample_job
):
  """Applicant can submit a valid job application with default status 'pending'."""
  url = reverse("apply_to_job", args=[sample_job.id])
  response = applicant_client.post(url, VALID_APP_PAYLOAD, format="json")

  assert response.status_code == 201
  assert response.data["data"]["status"] == "pending"
  assert response.data["data"]["applicant_username"] == applicant_user.username
  assert Application.objects.count() == 1


@pytest.mark.django_db
def test_duplicate_application_prevented(
    applicant_client, applicant_user, sample_job
):
  """Applying to the same job twice is blocked with 400 Bad Request."""
  url = reverse("apply_to_job", args=[sample_job.id])

  first = applicant_client.post(url, VALID_APP_PAYLOAD, format="json")
  assert first.status_code == 201

  second = applicant_client.post(url, VALID_APP_PAYLOAD, format="json")
  assert second.status_code == 400
  assert Application.objects.count() == 1


@pytest.mark.django_db
def test_recruiter_cannot_apply_to_job(recruiter_client, sample_job):
  """Recruiters are blocked from applying to jobs (403 Forbidden)."""
  url = reverse("apply_to_job", args=[sample_job.id])
  response = recruiter_client.post(url, VALID_APP_PAYLOAD, format="json")

  assert response.status_code == 403


@pytest.mark.django_db
@pytest.mark.parametrize(
    "bad_field,bad_value",
    [
        ("phone", "12345"),  # Fewer than 10 digits
        ("experience_years", 75),  # Above max 60 years
    ],
)
def test_application_serializer_validation(
    applicant_client, sample_job, bad_field, bad_value
):
  """Custom serializer validators reject short phones and invalid experience."""
  payload = {**VALID_APP_PAYLOAD, bad_field: bad_value}
  url = reverse("apply_to_job", args=[sample_job.id])
  response = applicant_client.post(url, payload, format="json")

  assert response.status_code == 400
  assert bad_field in response.data["errors"]


# -------------------------
# Viewing & Managing Applications (RBAC + Ownership)
# -------------------------


@pytest.mark.django_db
def test_applicant_can_view_my_applications_recruiter_forbidden(
    applicant_client, recruiter_client, applicant_user, sample_job
):
  """Applicants see their own applications; recruiters get 403."""
  Application.objects.create(
      job=sample_job, applicant=applicant_user, **VALID_APP_PAYLOAD
  )

  res_app = applicant_client.get(reverse("my_applications"))
  assert res_app.status_code == 200
  assert len(res_app.data["data"]) == 1

  res_rec = recruiter_client.get(reverse("my_applications"))
  assert res_rec.status_code == 403


@pytest.mark.django_db
def test_job_owner_can_view_applications_other_recruiter_forbidden(
    recruiter_client, other_recruiter_client, applicant_user, sample_job
):
  """Only the recruiter who owns the job can view its applications."""
  Application.objects.create(
      job=sample_job, applicant=applicant_user, **VALID_APP_PAYLOAD
  )
  url = reverse("view_applications", args=[sample_job.id])

  res_owner = recruiter_client.get(url)
  assert res_owner.status_code == 200
  assert len(res_owner.data["data"]) == 1

  res_other = other_recruiter_client.get(url)
  assert res_other.status_code == 403


@pytest.mark.django_db
def test_owner_recruiter_can_update_application_status(
    recruiter_client, applicant_user, sample_job
):
  """Job owner can shortlist or reject an application; invalid statuses return 400."""
  app = Application.objects.create(
      job=sample_job, applicant=applicant_user, **VALID_APP_PAYLOAD
  )
  url = reverse("update_status", args=[app.id])

  res_ok = recruiter_client.put(url, {"status": "shortlisted"}, format="json")
  assert res_ok.status_code == 200
  app.refresh_from_db()
  assert app.status == "shortlisted"

  res_bad = recruiter_client.put(url, {"status": "hired_instantly"}, format="json")
  assert res_bad.status_code == 400


@pytest.mark.django_db
def test_other_recruiter_and_applicant_cannot_update_status(
    other_recruiter_client, applicant_client, applicant_user, sample_job
):
  """Neither another recruiter nor the applicant can change application status (403)."""
  app = Application.objects.create(
      job=sample_job, applicant=applicant_user, **VALID_APP_PAYLOAD
  )
  url = reverse("update_status", args=[app.id])

  assert (
      other_recruiter_client.put(
          url, {"status": "rejected"}, format="json"
      ).status_code
      == 403
  )
  assert (
      applicant_client.put(
          url, {"status": "shortlisted"}, format="json"
      ).status_code
      == 403
  )