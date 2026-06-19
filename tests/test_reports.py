import pytest
from datetime import datetime
import uuid

from app.models import (
    db,
    User,
    InterviewSession,
    Score,
    Answer,
    Feedback,
    JobPosition,
    InterviewQuestion,
)

# =========================
# FIXTURE: AUTH
# =========================
@pytest.fixture
def auth_headers(client, app):
    unique_email = f"test_{uuid.uuid4().hex[:8]}@example.com"

    with app.app_context():
        user = User(name="Test User", email=unique_email)
        user.set_password("password123")
        db.session.add(user)
        db.session.commit()

    response = client.post("/auth/login", json={
        "email": unique_email,
        "password": "password123"
    })

    assert response.status_code == 200, response.json

    token = response.get_json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }, unique_email
# =========================
# FIXTURE: REPORT DATA
# =========================
@pytest.fixture
def seed_report_data(app, auth_headers):
    headers, email = auth_headers  # keep but not required further

    with app.app_context():
        user = User.query.filter_by(email=email).first()
        assert user is not None

        job = JobPosition(
            title="Software Engineer",
            description="Backend role"
        )
        db.session.add(job)
        db.session.flush()

        session = InterviewSession(
            user_id=user.id,
            job_position_id=job.id,
            status="completed",
            duration=60,
            start_time=datetime.utcnow(),
            end_time=datetime.utcnow(),
            analysis_results={"note": "good performance"}
        )
        db.session.add(session)
        db.session.flush()

        q1 = InterviewQuestion(
            session_id=session.id,
            question_text="Explain Python?"
        )

        q2 = InterviewQuestion(
            session_id=session.id,
            question_text="Why backend?"
        )

        db.session.add_all([q1, q2])
        db.session.flush()

        score = Score(
            session_id=session.id,
            technical_score=80,
            communication_score=70,
            behavioral_score=75,
            evaluation_confidence=0.9,
            final_interview_score=78
        )
        db.session.add(score)

        answer1 = Answer(
            session_id=session.id,
            question_id=q1.id,
            answer_text="I have experience in Python.",
            facial_confidence=0.8,
            eye_contact_percentage=0.7,
            stress_level=0.3,
            engagement_score=0.9
        )

        answer2 = Answer(
            session_id=session.id,
            question_id=q2.id,
            answer_text="I enjoy backend development.",
            facial_confidence=0.85,
            eye_contact_percentage=0.75,
            stress_level=0.25,
            engagement_score=0.92
        )

        db.session.add_all([answer1, answer2])
        db.session.flush()

        feedback = Feedback(
            answer_id=answer1.id,
            strengths="Good clarity",
            weaknesses="Minor hesitation",
            suggestions="Be more confident"
        )
        db.session.add(feedback)

        db.session.commit()

        return session.id

# =========================
# TEST 1
# =========================
def test_report_json_success(client, auth_headers, seed_report_data):
    headers, _ = auth_headers

    response = client.get(
        f"/sessions/{seed_report_data}/report",
        headers=headers
    )

    assert response.status_code == 200
    data = response.get_json()

    assert data["session_id"] == seed_report_data
    assert "final_interview_score" in data
    assert len(data["answers"]) == 2
    assert "feedback" in data["answers"][0]


# =========================
# TEST 2
# =========================
def test_report_requires_auth(client, seed_report_data):
    response = client.get(f"/sessions/{seed_report_data}/report")
    assert response.status_code in [401, 422]


# =========================
# TEST 3
# =========================
def test_report_scores(client, auth_headers, seed_report_data):
    headers, _ = auth_headers

    response = client.get(
        f"/sessions/{seed_report_data}/report",
        headers=headers
    )

    data = response.get_json()

    assert data["final_interview_score"] == 78
    assert data["technical_score"] == 80
    assert data["communication_score"] == 70
    assert data["behavioral_score"] == 75


# =========================
# TEST 4
# =========================
def test_report_answer_metrics(client, auth_headers, seed_report_data):
    headers, _ = auth_headers

    response = client.get(
        f"/sessions/{seed_report_data}/report",
        headers=headers
    )

    answer = response.get_json()["answers"][0]

    assert "facial_confidence" in answer
    assert "eye_contact_percentage" in answer
    assert "stress_level" in answer
    assert "engagement_score" in answer


# =========================
# TEST 5
# =========================
def test_report_pdf_export(client, auth_headers, seed_report_data):
    headers, _ = auth_headers

    response = client.get(
        f"/sessions/{seed_report_data}/export",
        headers=headers
    )

    assert response.status_code == 200
    assert response.mimetype == "application/pdf"
    assert "attachment" in response.headers.get("Content-Disposition", "")