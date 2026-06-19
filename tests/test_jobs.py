import pytest
from app.models import db, JobPosition, Skill


# =========================
# FIXTURE: CREATE TEST DATA
# =========================
@pytest.fixture
def seed_jobs(app):
    with app.app_context():

        # Create Job
        job = JobPosition(
            title="Software Engineer",
            description="Build backend systems"
        )

        db.session.add(job)
        db.session.commit()

        # Add Skills
        skill1 = Skill(
            name="Python",
            level="advanced",
            job_position_id=job.id
        )

        skill2 = Skill(
            name="Flask",
            level="intermediate",
            job_position_id=job.id
        )

        skill3 = Skill(
            name="SQL",
            level="intermediate",
            job_position_id=job.id
        )

        db.session.add_all([skill1, skill2, skill3])
        db.session.commit()

        return job.id


# =========================
# TEST 1: GET ALL JOBS
# =========================
def test_get_all_jobs(client, seed_jobs):
    response = client.get("/api/jobs/")

    assert response.status_code == 200

    data = response.json

    assert isinstance(data, list)
    assert len(data) >= 1


# =========================
# TEST 2: GET SINGLE JOB
# =========================
def test_get_job_detail(client, seed_jobs):
    job_position_id = seed_jobs

    response = client.get(f"/api/jobs/{job_position_id}")

    assert response.status_code == 200

    data = response.json

    assert data["title"] == "Software Engineer"
    assert "description" in data


# =========================
# TEST 3: JOB NOT FOUND
# =========================
def test_job_not_found(client):
    response = client.get("/api/jobs/99999")

    assert response.status_code == 404


# =========================
# TEST 4: INTERVIEW CONTEXT (AUTH REQUIRED)
# =========================
def test_interview_context_requires_auth(client, seed_jobs):
    job_position_id = seed_jobs

    response = client.get(
        f"/api/jobs/{job_position_id}/interview-context"
    )

    assert response.status_code in [401, 422]


# =========================
# TEST 5: RANDOM SKILL SELECTION
# =========================
def test_interview_context_randomness(
    client,
    seed_jobs,
    auth_headers,
    app
):
    """Verify that skill selection varies across calls"""

    with app.app_context():
        job = db.session.get(JobPosition, seed_jobs)

        # Add enough skills to create variation
        for i in range(4, 15):
            skill = Skill(
                name=f"Skill{i}",
                level="beginner",
                job_position_id=job.id
            )

            db.session.add(skill)

        db.session.commit()

    results = set()

    for _ in range(5):
        response = client.get(
            f"/api/jobs/{seed_jobs}/interview-context",
            headers=auth_headers
        )

        assert response.status_code == 200

        skills_str = ",".join(
            sorted(response.json["focused_skills"])
        )

        results.add(skills_str)

    # Should get different combinations
    assert len(results) > 1


# =========================
# FIXTURE: AUTH USER
# =========================
@pytest.fixture
def auth_headers(client, app):
    with app.app_context():
        from app.models import User

        user = User(
            name="Test User",
            email="jobtest@example.com"
        )

        user.set_password("password123")

        db.session.add(user)
        db.session.commit()

        login = client.post(
            "/auth/login",
            json={
                "email": "jobtest@example.com",
                "password": "password123"
            }
        )

        token = login.json["access_token"]

        yield {
            "Authorization": f"Bearer {token}"
        }

        # Cleanup
        db.session.delete(user)
        db.session.commit()


# =========================
# TEST 6: SKILL FORMAT
# =========================
def test_interview_context_skill_format(
    client,
    seed_jobs,
    auth_headers
):
    """Verify skills are formatted correctly"""

    response = client.get(
        f"/api/jobs/{seed_jobs}/interview-context",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json

    for skill in data["focused_skills"]:

        # Format: "SkillName (level)"
        assert "(" in skill
        assert ")" in skill

        parts = skill.split(" (")

        assert len(parts) == 2


# =========================
# TEST 7: INTERVIEW CONTEXT SUCCESS
# =========================
def test_interview_context_success(
    client,
    seed_jobs,
    auth_headers
):
    job_position_id = seed_jobs

    response = client.get(
        f"/api/jobs/{job_position_id}/interview-context",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.json

    assert "job_title" in data
    assert "description" in data
    assert "focused_skills" in data
    assert "interview_prompt" in data

    assert isinstance(data["focused_skills"], list)
    assert len(data["focused_skills"]) > 0


# =========================
# TEST 8: INVALID JOB
# =========================
def test_interview_context_invalid_job(
    client,
    auth_headers
):
    response = client.get(
        "/api/jobs/99999/interview-context",
        headers=auth_headers
    )

    assert response.status_code == 404