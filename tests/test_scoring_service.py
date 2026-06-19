# it connects:
# AI
# evaluation
# analytics
# final reports

import pytest
from unittest.mock import patch, MagicMock

from app.models import (
    db,
    User,
    InterviewSession,
    InterviewQuestion,  # ✅ FIXED
    Answer,
    JobPosition,
    Score,
)

from app.services.scoring_service import ScoringSystem


# =========================================================
# FIXTURE: CREATE SCORING SESSION
# =========================================================
@pytest.fixture
def scoring_session(app):
    with app.app_context():

        # -------------------------
        # User
        # -------------------------
        user = User(
            name="testuser",
            email="test@example.com"
        )
        user.set_password("hashed_password")

        db.session.add(user)
        db.session.commit()

        # -------------------------
        # Job
        # -------------------------
        job = JobPosition(
            title="Backend Engineer",
            description="Python Flask Backend Engineer",
            level="Mid"
        )

        db.session.add(job)
        db.session.commit()

        # -------------------------
        # Session
        # -------------------------
        session = InterviewSession(
            user_id=user.id,
            job_position_id=job.id,
            max_questions=5,
            status="in_progress"
        )

        db.session.add(session)
        db.session.commit()

        # -------------------------
        # Questions
        # -------------------------
        q1 = InterviewQuestion(
            question_text="Explain REST APIs",
            difficulty="medium",
            session_id=session.id
        )

        q2 = InterviewQuestion(
            question_text="What is SQLAlchemy?",
            difficulty="medium",
            session_id=session.id
        )

        db.session.add_all([q1, q2])
        db.session.commit()

        # -------------------------
        # Answers
        # -------------------------
        a1 = Answer(
            session_id=session.id,
            question_id=q1.id,
            answer_text="REST APIs allow communication between systems.",
            eye_contact_percentage=80,
            facial_confidence=75,
            stress_level=20,
            engagement_score=85
        )

        a2 = Answer(
            session_id=session.id,
            question_id=q2.id,
            answer_text="SQLAlchemy is a Python ORM.",
            eye_contact_percentage=70,
            facial_confidence=80,
            stress_level=30,
            engagement_score=90
        )

        db.session.add_all([a1, a2])
        db.session.commit()

        return session.id


# =========================================================
# TEST: SUCCESS FLOW
# =========================================================
@patch("app.services.scoring_service.ScoringSystem.calculate_final_session_score")
def test_process_and_save_final_score_success(
    mock_llm,
    app,
    scoring_session
):

    mock_llm.return_value = {
        "technical_score": 88,
        "communication_score": 82,
        "final_interview_score": 85,
    }

    with app.app_context():

        result = ScoringSystem.process_and_save_final_score(scoring_session)

        assert result["technical_score"] == 88
        assert result["communication_score"] == 82
        assert result["final_interview_score"] == 85

        score = Score.query.filter_by(session_id=scoring_session).first()

        assert score.technical_score == 88
        assert score.communication_score == 82
        assert score.final_interview_score == 85
        assert score.behavioral_score is not None
        assert score.evaluation_confidence is not None


# =========================================================
# TEST: INVALID SESSION
# =========================================================
def test_process_score_invalid_session(app):
    with app.app_context():

        result = ScoringSystem.process_and_save_final_score(999999)

        assert result["technical_score"] == 0
        assert result["communication_score"] == 0
        assert result["final_interview_score"] == 0


# =========================================================
# TEST: NO ANSWERS
# =========================================================
def test_process_score_no_answers(app):
    with app.app_context():

        user = User(name="emptyuser", email="empty@example.com")
        user.set_password("hashed")

        db.session.add(user)
        db.session.commit()

        job = JobPosition(
            title="Frontend Developer",
            description="React Developer",
            level="Junior"
        )

        db.session.add(job)
        db.session.commit()

        session = InterviewSession(
            user_id=user.id,
            job_position_id=job.id,
            max_questions=5,
            status="in_progress"
        )

        db.session.add(session)
        db.session.commit()

        result = ScoringSystem.process_and_save_final_score(session.id)

        assert result["technical_score"] == 0
        assert result["communication_score"] == 0
        assert result["final_interview_score"] == 0
        assert result["behavioral_score"] == 0
        assert result["evaluation_confidence"] == 0


# =========================================================
# TEST: LLM FAILURE
# =========================================================
@patch("app.services.scoring_service.ChatOpenAI")
def test_calculate_final_session_score_llm_failure(mock_llm):

    instance = MagicMock()
    instance.invoke.side_effect = Exception("OpenAI error")

    mock_llm.return_value = instance

    result = ScoringSystem.calculate_final_session_score(
        video_metrics={
            "avg_eye_contact": 80,
            "avg_confidence": 70,
            "avg_stress": 20,
            "avg_engagement": 85,
        },
        transcript="test",
        job_description="Backend Engineer"
    )

    # Failure now returns None (retryable) instead of fabricated zero scores.
    assert result is None


# =========================================================
# TEST: LLM SUCCESS
# =========================================================
@patch("app.services.scoring_service.ChatOpenAI")
def test_calculate_final_session_score_success(mock_llm):

    response = MagicMock()
    response.content = """
    {
        "technical_score": 90,
        "communication_score": 85,
        "final_interview_score": 88
    }
    """

    instance = MagicMock()
    instance.invoke.return_value = response

    mock_llm.return_value = instance

    result = ScoringSystem.calculate_final_session_score(
        video_metrics={
            "avg_eye_contact": 85,
            "avg_confidence": 80,
            "avg_stress": 15,
            "avg_engagement": 90,
        },
        transcript="good answer",
        job_description="Engineer"
    )

    assert result["technical_score"] == 90
    assert result["communication_score"] == 85
    assert result["final_interview_score"] == 88


# =========================================================
# TEST: INVALID JSON
# =========================================================
@patch("app.services.scoring_service.ChatOpenAI")
def test_calculate_final_session_score_invalid_json(mock_llm):

    response = MagicMock()
    response.content = "NOT JSON"

    instance = MagicMock()
    instance.invoke.return_value = response

    mock_llm.return_value = instance

    result = ScoringSystem.calculate_final_session_score(
        video_metrics={
            "avg_eye_contact": 80,
            "avg_confidence": 70,
            "avg_stress": 25,
            "avg_engagement": 88,
        },
        transcript="test",
        job_description="Engineer"
    )

    # Unparseable LLM output is treated as a (retryable) failure → None.
    assert result is None


# =========================================================
# TEST: PROCESS RETURNS None ON SCORING FAILURE (no junk save)
# =========================================================
@patch("app.services.scoring_service.ScoringSystem.calculate_final_session_score")
def test_process_and_save_final_score_failure_returns_none(
    mock_llm,
    app,
    scoring_session
):
    mock_llm.return_value = None  # simulate scoring failure

    with app.app_context():
        result = ScoringSystem.process_and_save_final_score(scoring_session)

        assert result is None
        # No Score row persisted, session left in_progress for retry.
        assert Score.query.filter_by(session_id=scoring_session).first() is None
        session = db.session.get(InterviewSession, scoring_session)
        assert session.status == "in_progress"