import io
import os
import pytest
from datetime import datetime, timedelta

from app.models import (
    db,
    User,
    JobPosition,
    AIModel,
    InterviewSession,
    InterviewQuestion,
    Answer,
    Score,
)


# =========================
# FIXTURE: AUTH
# =========================
@pytest.fixture
def auth_headers(client, app):
    with app.app_context():
        user = User(name="Test User", email="test@example.com")
        user.set_password("password123")

        db.session.add(user)
        db.session.commit()

    response = client.post("/auth/login", json={
        "email": "test@example.com",
        "password": "password123"
    })

    data = response.get_json()

    assert response.status_code == 200
    assert "access_token" in data

    return {"Authorization": f"Bearer {data['access_token']}"}


# =========================
# FIXTURE: BASE DATA
# =========================
@pytest.fixture
def seed_session_base(app):
    with app.app_context():
        user = User.query.filter_by(email="test@example.com").first()

        job = JobPosition(title="Backend Dev", description="API dev", level="Junior")
        db.session.add(job)
        db.session.commit()

        model = AIModel(model_name="gpt", version="1.0")
        db.session.add(model)
        db.session.commit()

        return {
            "user_id": user.id,
            "job_id": job.id,
            "model_id": model.id
        }


# =========================
# TEST 1: CREATE SESSION
# =========================
def test_create_session(client, auth_headers, seed_session_base):
    response = client.post(
        "/sessions",
        headers=auth_headers,
        json={
            "position_id": seed_session_base["job_id"],
            "session_type": "standard",
            "max_questions": 5
        }
    )

    assert response.status_code == 201

    data = response.get_json()
    assert data["status"] == "in_progress"
    assert data["job_position_id"] == seed_session_base["job_id"]


# =========================
# TEST 2: GET ALL SESSIONS
# =========================
def test_get_sessions(client, auth_headers, seed_session_base, app):
    with app.app_context():
        start = datetime.utcnow() - timedelta(minutes=12)
        session = InterviewSession(
            user_id=seed_session_base["user_id"],
            job_position_id=seed_session_base["job_id"],
            ai_model_id=seed_session_base["model_id"],
            status="completed",
            session_type="standard",
            start_time=start,
            end_time=start + timedelta(minutes=12),
        )
        db.session.add(session)
        db.session.flush()
        db.session.add(Score(
            session_id=session.id,
            technical_score=80,
            communication_score=85,
            behavioral_score=90,
            final_interview_score=87,
        ))
        db.session.commit()
        session_id = session.id

    response = client.get("/sessions", headers=auth_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert "sessions" in data

    history_item = next(s for s in data["sessions"] if s["id"] == session_id)
    assert history_item["overall_score"] == 87
    assert history_item["duration_minutes"] == 12
    assert history_item["end_time"] is not None


# =========================
# TEST 3: NEXT QUESTION (FIRST CALL)
# =========================
def test_next_question(client, auth_headers, seed_session_base):
    # create session first
    res = client.post(
        "/sessions",
        headers=auth_headers,
        json={
            "position_id": seed_session_base["job_id"],
            "session_type": "standard"
        }
    )

    session_id = res.get_json()["id"]

    response = client.post(
        f"/sessions/{session_id}/questions/next",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.get_json()
    assert "session_id" in data
    assert "question_text" in data


# =========================
# TEST 4: CREATE ANSWER
# =========================
def test_create_answer(client, auth_headers, seed_session_base, app):
    res = client.post(
        "/sessions",
        headers=auth_headers,
        json={
            "position_id": seed_session_base["job_id"],
            "session_type": "standard"
        }
    )

    session_id = res.get_json()["id"]

    # The answer's question_id must belong to this session.
    with app.app_context():
        q = InterviewQuestion(session_id=session_id, question_text="Q1")
        db.session.add(q)
        db.session.commit()
        question_id = q.id

    response = client.post(
        f"/sessions/{session_id}/answers",
        headers=auth_headers,
        json={"question_id": question_id}
    )

    assert response.status_code == 201

    data = response.get_json()
    assert data["status"] == "success"
    assert "answer_id" in data


# =========================
# TEST 5: GET QUESTIONS
# =========================
def test_get_questions(client, auth_headers, seed_session_base):
    res = client.post(
        "/sessions",
        headers=auth_headers,
        json={
            "position_id": seed_session_base["job_id"],
            "session_type": "standard"
        }
    )

    session_id = res.get_json()["id"]

    response = client.get(
        f"/sessions/{session_id}/questions",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert "questions" in response.get_json()


# =========================
# TEST 6: GET ANSWERS
# =========================
def test_get_answers(client, auth_headers, seed_session_base):
    res = client.post(
        "/sessions",
        headers=auth_headers,
        json={
            "position_id": seed_session_base["job_id"],
            "session_type": "standard"
        }
    )

    session_id = res.get_json()["id"]

    response = client.get(
        f"/sessions/{session_id}/answers",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert "answers" in response.get_json()


# =========================
# TEST 7: COMPLETE SESSION
# =========================
def test_complete_session(client, auth_headers, seed_session_base):
    res = client.post(
        "/sessions",
        headers=auth_headers,
        json={
            "position_id": seed_session_base["job_id"],
            "session_type": "standard"
        }
    )

    session_id = res.get_json()["id"]

    response = client.post(
        f"/sessions/{session_id}/complete",
        headers=auth_headers
    )

    assert response.status_code == 200

    data = response.get_json()
    assert data["status"] == "success"
    assert "final_interview_score" in data


def test_complete_generates_feedback_for_each_answer(
    client, auth_headers, seed_session_base, app, monkeypatch
):
    import app.routes.sessions as sessions_module

    # Avoid real OpenAI in scoring; return a valid score dict.
    monkeypatch.setattr(
        sessions_module.ScoringSystem,
        "process_and_save_final_score",
        staticmethod(
            lambda sid: {
                "final_interview_score": 70,
                "technical_score": 70,
                "communication_score": 70,
                "behavioral_score": 70,
                "evaluation_confidence": 70,
            }
        ),
    )

    # Record feedback generation calls instead of hitting the LLM.
    calls = []
    monkeypatch.setattr(
        sessions_module.FeedbackGenerator,
        "generate_and_save",
        staticmethod(
            lambda answer_id, transcript, question_text, behavioral_results=None: calls.append(
                answer_id
            )
        ),
    )

    session_id = _create_session(
        client, auth_headers, seed_session_base["job_id"], max_questions=5
    )
    with app.app_context():
        for i in range(2):
            q = InterviewQuestion(session_id=session_id, question_text=f"Q{i}")
            db.session.add(q)
            db.session.commit()
            a = Answer(session_id=session_id, question_id=q.id, answer_text=f"A{i}")
            db.session.add(a)
            db.session.commit()

    res = client.post(f"/sessions/{session_id}/complete", headers=auth_headers)

    assert res.status_code == 200
    # Feedback generated once per answer, at completion (not per submit).
    assert len(calls) == 2


def test_complete_scoring_failure_returns_503(
    client, auth_headers, seed_session_base, app, monkeypatch
):
    import app.routes.sessions as sessions_module

    # Simulate a genuine scoring failure (model unreachable / unparseable).
    monkeypatch.setattr(
        sessions_module.ScoringSystem,
        "process_and_save_final_score",
        staticmethod(lambda session_id: None),
    )

    res = client.post(
        "/sessions",
        headers=auth_headers,
        json={"position_id": seed_session_base["job_id"], "session_type": "quick"},
    )
    session_id = res.get_json()["id"]

    response = client.post(
        f"/sessions/{session_id}/complete", headers=auth_headers
    )

    assert response.status_code == 503
    assert "message" in response.get_json()

    # Session must stay in_progress (retryable) with no Score row.
    with app.app_context():
        session = db.session.get(InterviewSession, session_id)
        assert session.status == "in_progress"
        assert Score.query.filter_by(session_id=session_id).first() is None


def test_complete_blocks_while_processing(client, auth_headers, seed_session_base, app):
    session_id = _create_session(client, auth_headers, seed_session_base["job_id"])

    with app.app_context():
        q = InterviewQuestion(session_id=session_id, question_text="Q")
        db.session.add(q)
        db.session.commit()
        db.session.add(
            Answer(
                session_id=session_id,
                question_id=q.id,
                answer_text="A",
                media_status="processing",
            )
        )
        db.session.commit()

    response = client.post(f"/sessions/{session_id}/complete", headers=auth_headers)

    assert response.status_code == 409
    assert "message" in response.get_json()


def test_complete_ok_when_done(client, auth_headers, seed_session_base, app, monkeypatch):
    import app.routes.sessions as sessions_module

    monkeypatch.setattr(
        sessions_module.ScoringSystem,
        "process_and_save_final_score",
        staticmethod(
            lambda sid: {
                "final_interview_score": 82,
                "technical_score": 80,
                "communication_score": 84,
                "behavioral_score": 82,
                "evaluation_confidence": 90,
            }
        ),
    )
    monkeypatch.setattr(
        sessions_module.FeedbackGenerator,
        "generate_and_save",
        staticmethod(lambda *args, **kwargs: None),
    )

    session_id = _create_session(client, auth_headers, seed_session_base["job_id"])

    with app.app_context():
        statuses = [None, "done"]
        for i, status in enumerate(statuses):
            q = InterviewQuestion(session_id=session_id, question_text=f"Q{i}")
            db.session.add(q)
            db.session.commit()
            db.session.add(
                Answer(
                    session_id=session_id,
                    question_id=q.id,
                    answer_text=f"A{i}",
                    media_status=status,
                )
            )
            db.session.commit()

    response = client.post(f"/sessions/{session_id}/complete", headers=auth_headers)

    assert response.status_code == 200
    assert response.get_json()["status"] == "success"


# =========================
# TEST 8: AUTH REQUIRED
# =========================
def test_sessions_auth_required(client):
    response = client.get("/sessions")

    assert response.status_code in [401, 422]


# =========================
# SESSION DELETE TESTS
# =========================

def test_delete_session_success(client, auth_headers, seed_session_base, app):
    session_id = _create_session(client, auth_headers, seed_session_base["job_id"])

    with app.app_context():
        question = InterviewQuestion(session_id=session_id, question_text="Q1")
        db.session.add(question)
        db.session.commit()
        question_id = question.id

        answer = Answer(
            session_id=session_id,
            question_id=question_id,
            answer_text="A1",
        )
        db.session.add(answer)
        db.session.commit()
        answer_id = answer.id

    response = client.delete(f"/sessions/{session_id}", headers=auth_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "success"
    assert data["session_id"] == session_id

    list_response = client.get("/sessions", headers=auth_headers)
    assert list_response.status_code == 200
    session_ids = [s["id"] for s in list_response.get_json()["sessions"]]
    assert session_id not in session_ids

    with app.app_context():
        assert db.session.get(InterviewSession, session_id) is None
        assert db.session.get(InterviewQuestion, question_id) is None
        assert db.session.get(Answer, answer_id) is None


def test_delete_session_not_owned(client, auth_headers, seed_session_base, app):
    with app.app_context():
        other_user = User(name="Other User", email="other@example.com")
        other_user.set_password("password123")
        db.session.add(other_user)
        db.session.commit()

        session = InterviewSession(
            user_id=other_user.id,
            job_position_id=seed_session_base["job_id"],
            status="in_progress",
        )
        db.session.add(session)
        db.session.commit()
        session_id = session.id

    response = client.delete(f"/sessions/{session_id}", headers=auth_headers)

    assert response.status_code == 404

    with app.app_context():
        assert db.session.get(InterviewSession, session_id) is not None


def test_delete_session_missing(client, auth_headers):
    response = client.delete("/sessions/999999", headers=auth_headers)

    assert response.status_code == 404


def test_delete_session_auth_required(client):
    response = client.delete("/sessions/999999")

    assert response.status_code in [401, 422]


def test_feedback_prompt_requests_single_sentence(monkeypatch):
    captured = {}

    class _FakeLLM:
        def __init__(self, *a, **k):
            pass

        def invoke(self, prompt):
            captured["prompt"] = prompt

            class _R:
                content = '{"strengths":"s","weaknesses":"w","suggestions":"x"}'

            return _R()

    monkeypatch.setattr("app.services.feedback_generator.ChatOpenAI", _FakeLLM)
    from app.services.feedback_generator import FeedbackGenerator

    out = FeedbackGenerator.generate_behavioral_feedback("ans", "q")

    assert out == {"strengths": "s", "weaknesses": "w", "suggestions": "x"}
    assert "one concise sentence" in captured["prompt"].lower()


# =========================
# PROGRESS SUMMARY TESTS
# =========================

def _seed_progress_session(
    app,
    user_id,
    job_id,
    start,
    minutes=10,
    status="completed",
    final_score=70,
    technical_score=70,
    communication_score=70,
    behavioral_score=70,
    with_score=True,
):
    with app.app_context():
        session = InterviewSession(
            user_id=user_id,
            job_position_id=job_id,
            status=status,
            session_type="quick",
            start_time=start,
            end_time=start + timedelta(minutes=minutes),
        )
        db.session.add(session)
        db.session.commit()
        session_id = session.id

        if with_score:
            score = Score(
                session_id=session_id,
                technical_score=technical_score,
                communication_score=communication_score,
                behavioral_score=behavioral_score,
                final_interview_score=final_score,
            )
            db.session.add(score)
            db.session.commit()

        return session_id


def test_progress_empty(client, auth_headers):
    response = client.get("/progress/summary", headers=auth_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert data["avg_score"] == 0
    assert data["best_score"] == 0
    assert data["completed_sessions"] == 0
    assert data["trend"] == []
    assert data["weakest_category"] is None


def test_progress_aggregates(client, auth_headers, seed_session_base, app):
    starts = [
        datetime(2026, 1, 1, 10, 0, 0),
        datetime(2026, 1, 2, 10, 0, 0),
        datetime(2026, 1, 3, 10, 0, 0),
    ]
    scores = [
        (80, 70, 60, 50),
        (90, 80, 70, 60),
        (70, 60, 50, 40),
    ]
    for start, score_values in zip(starts, scores):
        _seed_progress_session(
            app,
            seed_session_base["user_id"],
            seed_session_base["job_id"],
            start,
            final_score=score_values[0],
            technical_score=score_values[1],
            communication_score=score_values[2],
            behavioral_score=score_values[3],
        )

    response = client.get("/progress/summary", headers=auth_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert data["avg_score"] == 80.0
    assert data["best_score"] == 90
    assert data["completed_sessions"] == 3
    assert data["category_averages"] == {
        "technical": 70.0,
        "communication": 60.0,
        "behavioral": 50.0,
    }
    assert data["weakest_category"] == "Behavioral"
    assert len(data["trend"]) == 3
    assert [item["date"] for item in data["trend"]] == [
        starts[0].isoformat(),
        starts[1].isoformat(),
        starts[2].isoformat(),
    ]
    assert set(data["trend"][0].keys()) == {
        "session_id",
        "date",
        "job_title",
        "session_type",
        "final_score",
        "technical_score",
        "communication_score",
        "behavioral_score",
    }
    assert data["trend"][0]["job_title"] == "Backend Dev"


def test_progress_practice_minutes_from_timestamps(
    client, auth_headers, seed_session_base, app
):
    _seed_progress_session(
        app,
        seed_session_base["user_id"],
        seed_session_base["job_id"],
        datetime(2026, 1, 1, 10, 0, 0),
        minutes=12,
    )

    response = client.get("/progress/summary", headers=auth_headers)

    assert response.status_code == 200
    assert response.get_json()["total_practice_minutes"] == 12


def test_progress_excludes_in_progress(client, auth_headers, seed_session_base, app):
    _seed_progress_session(
        app,
        seed_session_base["user_id"],
        seed_session_base["job_id"],
        datetime(2026, 1, 1, 10, 0, 0),
    )
    _seed_progress_session(
        app,
        seed_session_base["user_id"],
        seed_session_base["job_id"],
        datetime(2026, 1, 2, 10, 0, 0),
        status="in_progress",
        with_score=False,
    )

    response = client.get("/progress/summary", headers=auth_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert data["completed_sessions"] == 1
    assert len(data["trend"]) == 1


def test_progress_not_other_users(client, auth_headers, seed_session_base, app):
    with app.app_context():
        other_user = User(name="Progress Other", email="progress_other@example.com")
        other_user.set_password("password123")
        db.session.add(other_user)
        db.session.commit()
        other_user_id = other_user.id

    _seed_progress_session(
        app,
        other_user_id,
        seed_session_base["job_id"],
        datetime(2026, 1, 1, 10, 0, 0),
    )

    response = client.get("/progress/summary", headers=auth_headers)

    assert response.status_code == 200
    data = response.get_json()
    assert data["completed_sessions"] == 0
    assert data["trend"] == []


def test_progress_auth_required(client):
    response = client.get("/progress/summary")

    assert response.status_code in [401, 422]


# =========================
# PHASE-1 REGRESSION TESTS
# (all OpenAI-free)
# =========================

def _create_session(client, auth_headers, job_id, max_questions=5):
    res = client.post(
        "/sessions",
        headers=auth_headers,
        json={
            "position_id": job_id,
            "session_type": "standard",
            "max_questions": max_questions,
        },
    )
    assert res.status_code == 201
    return res.get_json()["id"]


def test_next_question_finishes_at_max(client, auth_headers, seed_session_base, app):
    """Once the session already has max_questions questions, /questions/next
    returns is_finished WITHOUT invoking the LLM graph."""
    session_id = _create_session(
        client, auth_headers, seed_session_base["job_id"], max_questions=2
    )

    with app.app_context():
        for i in range(2):
            db.session.add(
                InterviewQuestion(session_id=session_id, question_text=f"Q{i+1}")
            )
        db.session.commit()

    res = client.post(f"/sessions/{session_id}/questions/next", headers=auth_headers)
    assert res.status_code == 200

    data = res.get_json()
    assert data["is_finished"] is True
    assert data["question_id"] is None
    assert data["question_count"] == 2


def test_next_question_increments(
    client, auth_headers, seed_session_base, app, monkeypatch
):
    """A fresh session's first /questions/next returns a question and count=1.
    The LLM graph is stubbed so the test never calls OpenAI."""
    import app.routes.sessions as sessions_module

    class _FakeGraph:
        def invoke(self, state):
            return {"current_question": "Mock question?"}

    monkeypatch.setattr(sessions_module, "interview_graph", _FakeGraph())

    session_id = _create_session(
        client, auth_headers, seed_session_base["job_id"], max_questions=5
    )

    res = client.post(f"/sessions/{session_id}/questions/next", headers=auth_headers)
    assert res.status_code == 200

    data = res.get_json()
    assert data["is_finished"] is False
    assert data["question_count"] == 1
    assert data["question_text"] == "Mock question?"
    assert data["question_id"] is not None


def test_next_question_model_error_returns_503(
    client, auth_headers, seed_session_base, monkeypatch
):
    import app.routes.sessions as sessions_module

    class _FailingGraph:
        def invoke(self, state):
            raise Exception("model unavailable")

    monkeypatch.setattr(sessions_module, "interview_graph", _FailingGraph())

    session_id = _create_session(
        client, auth_headers, seed_session_base["job_id"], max_questions=5
    )

    res = client.post(f"/sessions/{session_id}/questions/next", headers=auth_headers)

    assert res.status_code == 503
    assert "message" in res.get_json()


def test_next_question_missing_field_returns_503(
    client, auth_headers, seed_session_base, app, monkeypatch
):
    import app.routes.sessions as sessions_module

    class _MissingQuestionGraph:
        def invoke(self, state):
            return {}

    monkeypatch.setattr(sessions_module, "interview_graph", _MissingQuestionGraph())

    session_id = _create_session(
        client, auth_headers, seed_session_base["job_id"], max_questions=5
    )

    res = client.post(f"/sessions/{session_id}/questions/next", headers=auth_headers)

    assert res.status_code == 503
    assert "message" in res.get_json()

    with app.app_context():
        question_count = InterviewQuestion.query.filter_by(
            session_id=session_id
        ).count()
        assert question_count == 0


def test_answer_stores_text_and_validates_question(
    client, auth_headers, seed_session_base, app
):
    """POST /answers stores answer_text; a question_id from another session
    is rejected with 404."""
    session_id = _create_session(client, auth_headers, seed_session_base["job_id"])

    with app.app_context():
        q = InterviewQuestion(
            session_id=session_id, question_text="Tell me about yourself"
        )
        db.session.add(q)
        db.session.commit()
        question_id = q.id

        # A question owned by a DIFFERENT session.
        other = InterviewSession(
            user_id=seed_session_base["user_id"],
            job_position_id=seed_session_base["job_id"],
            status="in_progress",
        )
        db.session.add(other)
        db.session.commit()
        other_q = InterviewQuestion(session_id=other.id, question_text="Other Q")
        db.session.add(other_q)
        db.session.commit()
        foreign_question_id = other_q.id

    # Valid: answer_text is stored.
    ok = client.post(
        f"/sessions/{session_id}/answers",
        headers=auth_headers,
        json={"question_id": question_id, "answer_text": "My name is Test."},
    )
    assert ok.status_code == 201

    listing = client.get(
        f"/sessions/{session_id}/answers", headers=auth_headers
    ).get_json()
    assert any(a["answer_text"] == "My name is Test." for a in listing["answers"])

    # Invalid: question belongs to a different session.
    bad = client.post(
        f"/sessions/{session_id}/answers",
        headers=auth_headers,
        json={"question_id": foreign_question_id, "answer_text": "x"},
    )
    assert bad.status_code == 404


def test_finalize_validates_session_ownership(
    client, auth_headers, seed_session_base, app
):
    """finalize rejects an answer from another session (404) and succeeds
    without the LLM when generate_feedback is false."""
    session_a = _create_session(client, auth_headers, seed_session_base["job_id"])
    session_b = _create_session(client, auth_headers, seed_session_base["job_id"])

    with app.app_context():
        q = InterviewQuestion(session_id=session_a, question_text="Q in A")
        db.session.add(q)
        db.session.commit()
        question_id = q.id

    start = client.post(
        f"/sessions/{session_a}/answers",
        headers=auth_headers,
        json={"question_id": question_id, "answer_text": "answer in A"},
    )
    answer_id = start.get_json()["answer_id"]

    # Wrong session -> 404.
    wrong = client.post(
        f"/sessions/{session_b}/answers/{answer_id}/finalize",
        headers=auth_headers,
        json={"generate_feedback": False},
    )
    assert wrong.status_code == 404

    # Correct session, no feedback generation -> 200 (no OpenAI).
    good = client.post(
        f"/sessions/{session_a}/answers/{answer_id}/finalize",
        headers=auth_headers,
        json={"generate_feedback": False},
    )
    assert good.status_code == 200
    assert good.get_json()["status"] == "success"


# =========================
# PHASE-2 MEDIA TESTS
# (monkeypatch _run_media_analysis — no real Whisper/CV models)
# =========================

class _InlineThread:
    def __init__(self, target=None, args=(), daemon=None):
        self._target = target
        self._args = args

    def start(self):
        self._target(*self._args)


def _seed_answer(client, auth_headers, app, job_id):
    """Create a session + question + (empty) answer; return (session_id, answer_id)."""
    session_id = _create_session(client, auth_headers, job_id)
    with app.app_context():
        q = InterviewQuestion(session_id=session_id, question_text="Tell me about yourself")
        db.session.add(q)
        db.session.commit()
        question_id = q.id
    res = client.post(
        f"/sessions/{session_id}/answers",
        headers=auth_headers,
        json={"question_id": question_id},
    )
    return session_id, res.get_json()["answer_id"]


def test_media_missing_file_400(client, auth_headers, seed_session_base, app):
    session_id, answer_id = _seed_answer(client, auth_headers, app, seed_session_base["job_id"])
    res = client.post(
        f"/sessions/{session_id}/answers/{answer_id}/media",
        headers=auth_headers,
        data={},
        content_type="multipart/form-data",
    )
    assert res.status_code == 400


def test_media_cross_session_404(client, auth_headers, seed_session_base, app, monkeypatch):
    import app.routes.sessions as sessions_module
    monkeypatch.setattr(
        sessions_module, "_run_media_analysis",
        lambda p: {"transcript": "x", "duration": 1.0, "metrics": {}},
    )
    _session_a, answer_id = _seed_answer(client, auth_headers, app, seed_session_base["job_id"])
    session_b = _create_session(client, auth_headers, seed_session_base["job_id"])
    res = client.post(
        f"/sessions/{session_b}/answers/{answer_id}/media",
        headers=auth_headers,
        data={"file": (io.BytesIO(b"data"), "a.mp4")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 404


def test_media_success_stores_metrics_and_cleans_up(
    client, auth_headers, seed_session_base, app, monkeypatch
):
    import app.routes.sessions as sessions_module

    monkeypatch.setattr(sessions_module, "_run_media_analysis", lambda p: {
        "transcript": "I am a backend developer.",
        "duration": 12.0,
        "metrics": {"confidence": 80.0, "eye_contact_score": 75.0,
                    "stress": 20.0, "engagement": 90.0},
    })
    monkeypatch.setattr(sessions_module.threading, "Thread", _InlineThread)
    session_id, answer_id = _seed_answer(client, auth_headers, app, seed_session_base["job_id"])
    res = client.post(
        f"/sessions/{session_id}/answers/{answer_id}/media",
        headers=auth_headers,
        data={"file": (io.BytesIO(b"fakevideo"), "answer.mp4")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 202
    data = res.get_json()
    assert data["answer_id"] == answer_id
    assert data["media_status"] == "processing"

    status = client.get(
        f"/sessions/{session_id}/answers/{answer_id}/media/status",
        headers=auth_headers,
    )
    assert status.status_code == 200
    status_data = status.get_json()
    assert status_data["media_status"] == "done"
    assert status_data["metrics"]["facial_confidence"] == 80.0
    assert status_data["metrics"]["eye_contact_percentage"] == 75.0

    with app.app_context():
        a = db.session.get(Answer, answer_id)
        assert a.answer_text == "I am a backend developer."
        assert a.duration == 12
        assert a.media_status == "done"
        assert a.eye_contact_percentage == 75.0
        assert a.stress_level == 20.0

    # Temp upload file is removed after processing.
    from app.config import Config
    if os.path.isdir(Config.UPLOAD_FOLDER):
        leftovers = [f for f in os.listdir(Config.UPLOAD_FOLDER)
                     if f.startswith(f"answer_{answer_id}_")]
        assert leftovers == []


def test_media_processor_error_saves_transcript_with_warning(
    client, auth_headers, seed_session_base, app, monkeypatch
):
    import app.routes.sessions as sessions_module

    monkeypatch.setattr(sessions_module, "_run_media_analysis", lambda p: {
        "transcript": "short answer",
        "duration": 2.0,
        "metrics": {"error": "Clip too short"},
    })
    monkeypatch.setattr(sessions_module.threading, "Thread", _InlineThread)
    session_id, answer_id = _seed_answer(client, auth_headers, app, seed_session_base["job_id"])
    res = client.post(
        f"/sessions/{session_id}/answers/{answer_id}/media",
        headers=auth_headers,
        data={"file": (io.BytesIO(b"x"), "answer.mp4")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 202
    data = res.get_json()
    assert data["media_status"] == "processing"

    status = client.get(
        f"/sessions/{session_id}/answers/{answer_id}/media/status",
        headers=auth_headers,
    )
    assert status.status_code == 200
    status_data = status.get_json()
    assert status_data["media_status"] == "done"
    assert status_data["metrics"]["facial_confidence"] is None

    with app.app_context():
        a = db.session.get(Answer, answer_id)
        assert a.answer_text == "short answer"
        assert a.facial_confidence is None
        assert a.media_status == "done"
