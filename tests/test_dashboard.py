import pytest
from datetime import datetime, timezone, timedelta
from app.models import db, User, InterviewSession, Score, JobPosition


# =========================
# FIXTURE: CREATE JOB POSITION
# =========================
@pytest.fixture
def job_position(app):
    """Create a test job position"""
    with app.app_context():
        position = JobPosition(
            title="Software Engineer",
            description="Test position",
            level="Mid"
        )
        db.session.add(position)
        db.session.commit()
        yield position


# =========================
# FIXTURE: CLEANUP SESSIONS
# =========================
@pytest.fixture
def cleanup_sessions(app):
    """Clean up sessions before and after each test"""
    with app.app_context():
        yield
        # Cleanup after test
        Score.query.delete()
        InterviewSession.query.delete()
        db.session.commit()


# =========================
# HELPER: GET USER ID FROM TOKEN
# =========================
def get_user_id_from_token(auth_headers):
    """Extract user_id from auth headers"""
    from flask_jwt_extended import decode_token
    token = auth_headers["Authorization"].split(" ")[1]  # Remove "Bearer "
    decoded = decode_token(token)
    return int(decoded["sub"])


# =========================
# FIXTURE: SEED BASIC DATA
# =========================
@pytest.fixture
def seed_dashboard_data(app, auth_headers, cleanup_sessions, job_position):
    """Create basic dashboard test data"""
    with app.app_context():
        user_id = get_user_id_from_token(auth_headers)
        
        # Create 2 sessions with scores
        session1 = InterviewSession(
            user_id=user_id,
            job_position_id=job_position.id,  # ADD THIS
            status="completed",
            duration=30,
            end_time=datetime.now(timezone.utc)
        )
        
        session2 = InterviewSession(
            user_id=user_id,
            job_position_id=job_position.id,  # ADD THIS
            status="completed",
            duration=45,
            end_time=datetime.now(timezone.utc)
        )
        
        db.session.add_all([session1, session2])
        db.session.commit()
        
        score1 = Score(
            session_id=session1.id,
            final_interview_score=80
        )
        
        score2 = Score(
            session_id=session2.id,
            final_interview_score=60
        )
        
        db.session.add_all([score1, score2])
        db.session.commit()


# =========================
# FIXTURE: HIGH PERFORMANCE
# =========================
@pytest.fixture
def seed_high_performance_data(app, auth_headers, cleanup_sessions, job_position):
    """Create high-performance session (score >= 80)"""
    with app.app_context():
        user_id = get_user_id_from_token(auth_headers)
        
        session = InterviewSession(
            user_id=user_id,
            job_position_id=job_position.id,
            status="completed",
            duration=30,
            end_time=datetime.now(timezone.utc)
        )
        db.session.add(session)
        db.session.commit()
        
        score = Score(
            session_id=session.id,
            final_interview_score=85
        )
        db.session.add(score)
        db.session.commit()


# =========================
# FIXTURE: MEDIUM PERFORMANCE
# =========================
@pytest.fixture
def seed_medium_performance_data(app, auth_headers, cleanup_sessions, job_position):
    """Create medium-performance session (score 60-79)"""
    with app.app_context():
        user_id = get_user_id_from_token(auth_headers)
        
        session = InterviewSession(
            user_id=user_id,
            job_position_id=job_position.id,
            status="completed",
            duration=30,
            end_time=datetime.now(timezone.utc)
        )
        db.session.add(session)
        db.session.commit()
        
        score = Score(
            session_id=session.id,
            final_interview_score=70
        )
        db.session.add(score)
        db.session.commit()


# =========================
# FIXTURE: LOW PERFORMANCE
# =========================
@pytest.fixture
def seed_low_performance_data(app, auth_headers, cleanup_sessions, job_position):
    """Create low-performance session (score 40-59)"""
    with app.app_context():
        user_id = get_user_id_from_token(auth_headers)
        
        session = InterviewSession(
            user_id=user_id,
            job_position_id=job_position.id,
            status="completed",
            duration=30,
            end_time=datetime.now(timezone.utc)
        )
        db.session.add(session)
        db.session.commit()
        
        score = Score(
            session_id=session.id,
            final_interview_score=50
        )
        db.session.add(score)
        db.session.commit()


# =========================
# FIXTURE: BEGINNER PERFORMANCE
# =========================
@pytest.fixture
def seed_beginner_performance_data(app, auth_headers, cleanup_sessions, job_position):
    """Create beginner-performance session (score < 40)"""
    with app.app_context():
        user_id = get_user_id_from_token(auth_headers)
        
        session = InterviewSession(
            user_id=user_id,
            job_position_id=job_position.id,
            status="completed",
            duration=30,
            end_time=datetime.now(timezone.utc)
        )
        db.session.add(session)
        db.session.commit()
        
        score = Score(
            session_id=session.id,
            final_interview_score=25
        )
        db.session.add(score)
        db.session.commit()


# =========================
# FIXTURE: OLD SESSIONS
# =========================
@pytest.fixture
def seed_old_sessions_data(app, auth_headers, cleanup_sessions, job_position):
    """Create old sessions from 14 days ago (should be excluded from weekly stats)"""
    with app.app_context():
        user_id = get_user_id_from_token(auth_headers)
        
        old_session = InterviewSession(
            user_id=user_id,
            job_position_id=job_position.id,
            status="completed",
            duration=60,
            end_time=datetime.now(timezone.utc) - timedelta(days=14)
        )
        db.session.add(old_session)
        db.session.commit()
        
        old_score = Score(
            session_id=old_session.id,
            final_interview_score=100
        )
        db.session.add(old_score)
        db.session.commit()


# =========================
# FIXTURE: MIXED SESSIONS
# =========================
@pytest.fixture
def seed_mixed_sessions_data(app, auth_headers, cleanup_sessions, job_position):
    """Create mix of recent and old sessions"""
    with app.app_context():
        user_id = get_user_id_from_token(auth_headers)
        
        # Recent session
        recent = InterviewSession(
            user_id=user_id,
            job_position_id=job_position.id,
            status="completed",
            duration=30,
            end_time=datetime.now(timezone.utc)
        )
        
        # Old session
        old = InterviewSession(
            user_id=user_id,
            job_position_id=job_position.id,
            status="completed",
            duration=60,
            end_time=datetime.now(timezone.utc) - timedelta(days=14)
        )
        
        db.session.add_all([recent, old])
        db.session.commit()
        
        recent_score = Score(
            session_id=recent.id,
            final_interview_score=75
        )
        
        old_score = Score(
            session_id=old.id,
            final_interview_score=100
        )
        
        db.session.add_all([recent_score, old_score])
        db.session.commit()


# =========================
# FIXTURE: IN-PROGRESS SESSIONS
# =========================
@pytest.fixture
def seed_in_progress_sessions_data(app, auth_headers, cleanup_sessions, job_position):
    """Create in-progress sessions (should be excluded)"""
    with app.app_context():
        user_id = get_user_id_from_token(auth_headers)
        
        in_progress = InterviewSession(
            user_id=user_id,
            job_position_id=job_position.id,
            status="in_progress",
            duration=None,
            end_time=None
        )
        
        completed = InterviewSession(
            user_id=user_id,
            job_position_id=job_position.id,
            status="completed",
            duration=30,
            end_time=datetime.now(timezone.utc)
        )
        
        db.session.add_all([in_progress, completed])
        db.session.commit()
        
        completed_score = Score(
            session_id=completed.id,
            final_interview_score=70
        )
        
        db.session.add(completed_score)
        db.session.commit()


# =========================
# BASIC FUNCTIONALITY TESTS
# =========================

def test_dashboard_success(client, auth_headers, seed_dashboard_data):
    """Test dashboard endpoint returns all required fields"""
    response = client.get("/dashboard/stats", headers=auth_headers)

    assert response.status_code == 200

    data = response.json

    assert "weekly_avg_interview_score" in data
    assert "total_practice_minutes" in data
    assert "completed_sessions_this_week" in data
    assert "status_message" in data


def test_dashboard_requires_auth(client):
    """Test dashboard endpoint requires authentication"""
    response = client.get("/dashboard/stats")

    assert response.status_code in [401, 422]


def test_dashboard_with_invalid_token(client):
    """Test dashboard with invalid JWT token"""
    response = client.get(
        "/dashboard/stats",
        headers={"Authorization": "Bearer invalid_token"}
    )

    assert response.status_code == 422


# =========================
# CALCULATION TESTS
# =========================

def test_dashboard_average_score(client, auth_headers, seed_dashboard_data):
    """Test average score calculation (80+60)/2 = 70"""
    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    assert round(data["weekly_avg_interview_score"]) == 70


def test_dashboard_total_time(client, auth_headers, seed_dashboard_data):
    """Test total practice time calculation (30+45 = 75)"""
    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    assert data["total_practice_minutes"] == 75


def test_dashboard_session_count(client, auth_headers, seed_dashboard_data):
    """Test completed session count"""
    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    assert data["completed_sessions_this_week"] == 2


# =========================
# EDGE CASE TESTS
# =========================

def test_dashboard_no_sessions(client, auth_headers, cleanup_sessions):
    """Test dashboard with no sessions"""
    response = client.get("/dashboard/stats", headers=auth_headers)

    assert response.status_code == 200
    data = response.json

    assert data["weekly_avg_interview_score"] == 0
    assert data["total_practice_minutes"] == 0
    assert data["completed_sessions_this_week"] == 0


def test_dashboard_old_sessions_excluded(client, auth_headers, seed_old_sessions_data):
    """Test that sessions older than 1 week are excluded from weekly stats"""
    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    # Old session should not count
    assert data["completed_sessions_this_week"] == 0
    assert data["weekly_avg_interview_score"] == 0


def test_dashboard_mixed_sessions(client, auth_headers, seed_mixed_sessions_data):
    """Test with mix of recent and old sessions"""
    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    # Only recent session should count
    assert data["completed_sessions_this_week"] == 1
    assert data["weekly_avg_interview_score"] == 75.0
    assert data["total_practice_minutes"] == 30


def test_dashboard_in_progress_sessions_excluded(client, auth_headers, seed_in_progress_sessions_data):
    """Test that in-progress sessions are excluded"""
    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    # Only completed session should count
    assert data["completed_sessions_this_week"] == 1
    assert data["weekly_avg_interview_score"] == 70.0


# =========================
# RESPONSE TYPE TESTS
# =========================

def test_dashboard_response_types(client, auth_headers, seed_dashboard_data):
    """Verify response data types"""
    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    assert isinstance(data["weekly_avg_interview_score"], (int, float))
    assert isinstance(data["total_practice_minutes"], int)
    assert isinstance(data["completed_sessions_this_week"], int)
    assert isinstance(data["status_message"], str)


def test_dashboard_score_is_float(client, auth_headers, seed_dashboard_data):
    """Test score is returned as float"""
    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    assert isinstance(data["weekly_avg_interview_score"], float)


# =========================
# STATUS MESSAGE TESTS
# =========================

def test_dashboard_status_message_excellent(client, auth_headers, seed_high_performance_data):
    """Test status message for excellent performance (≥80)"""
    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    assert "mastering" in data["status_message"].lower()
    assert "🔥" in data["status_message"]


def test_dashboard_status_message_good(client, auth_headers, seed_medium_performance_data):
    """Test status message for good performance (60-79)"""
    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    assert "Great progress" in data["status_message"]
    assert "🚀" in data["status_message"]


def test_dashboard_status_message_fair(client, auth_headers, seed_low_performance_data):
    """Test status message for fair performance (40-59)"""
    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    assert "Good effort" in data["status_message"]
    assert "💪" in data["status_message"]


def test_dashboard_status_message_beginner(client, auth_headers, seed_beginner_performance_data):
    """Test status message for beginner performance (<40)"""
    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    assert "getting started" in data["status_message"].lower()
    assert "📈" in data["status_message"]


def test_dashboard_status_message_no_sessions(client, auth_headers, cleanup_sessions):
    """Test status message with no sessions"""
    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    assert "getting started" in data["status_message"].lower()


# =========================
# USER ISOLATION TESTS
# =========================

def test_dashboard_user_isolation(client, app, job_position):
    """Test that users can only see their own stats"""
    # Create user 1
    user1_data = {
        "name": "Dashboard User One",
        "email": "dashuser1@test.com",
        "password": "ValidPass123"
    }
    r1 = client.post("/auth/register", json=user1_data)
    assert r1.status_code == 201
    user1_id = r1.json["id"]

    # Create user 2
    user2_data = {
        "name": "Dashboard User Two",
        "email": "dashuser2@test.com",
        "password": "ValidPass123"
    }
    r2 = client.post("/auth/register", json=user2_data)
    assert r2.status_code == 201
    user2_id = r2.json["id"]

    # Login as user 1
    login1 = client.post("/auth/login", json={
        "email": "dashuser1@test.com",
        "password": "ValidPass123"
    })
    assert login1.status_code == 200
    token1 = login1.json["access_token"]
    headers1 = {"Authorization": f"Bearer {token1}"}

    # Add high-performance session for user 2 only
    with app.app_context():
        session = InterviewSession(
            user_id=user2_id,
            job_position_id=job_position.id,  # ADD THIS
            status="completed",
            duration=60,
            end_time=datetime.now(timezone.utc)
        )
        db.session.add(session)
        db.session.commit()

        score = Score(
            session_id=session.id,
            final_interview_score=90
        )
        db.session.add(score)
        db.session.commit()

    # User 1 should see only their stats (0 sessions)
    response = client.get("/dashboard/stats", headers=headers1)
    data = response.json

    assert response.status_code == 200
    assert data["completed_sessions_this_week"] == 0
    assert data["weekly_avg_interview_score"] == 0


# =========================
# PRECISION/ROUNDING TESTS
# =========================

def test_dashboard_average_score_rounding(client, auth_headers, app, cleanup_sessions, job_position):
    """Test score rounding to 1 decimal place"""
    with app.app_context():
        user_id = get_user_id_from_token(auth_headers)
        
        # Create sessions with scores that result in repeating decimal
        for score_val in [66, 67, 68]:
            session = InterviewSession(
                user_id=user_id,
                job_position_id=job_position.id,
                status="completed",
                duration=30,
                end_time=datetime.now(timezone.utc)
            )
            db.session.add(session)
            db.session.commit()
            
            score = Score(
                session_id=session.id,
                final_interview_score=score_val
            )
            db.session.add(score)
            db.session.commit()

    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    # (66+67+68)/3 = 67.0
    assert data["weekly_avg_interview_score"] == 67.0


def test_dashboard_score_with_decimal_result(client, auth_headers, app, cleanup_sessions, job_position):
    """Test score with decimal result"""
    with app.app_context():
        user_id = get_user_id_from_token(auth_headers)
        
        # Create sessions that give decimal average
        for score_val in [80, 81]:
            session = InterviewSession(
                user_id=user_id,
                job_position_id=job_position.id,
                status="completed",
                duration=30,
                end_time=datetime.now(timezone.utc)
            )
            db.session.add(session)
            db.session.commit()
            
            score = Score(
                session_id=session.id,
                final_interview_score=score_val
            )
            db.session.add(score)
            db.session.commit()

    response = client.get("/dashboard/stats", headers=auth_headers)
    data = response.json

    # (80+81)/2 = 80.5
    assert data["weekly_avg_interview_score"] == 80.5


# =========================
# PERFORMANCE TESTS
# =========================

def test_dashboard_with_many_sessions(client, auth_headers, app, cleanup_sessions, job_position):
    """Test dashboard performance with 50 sessions"""
    with app.app_context():
        user_id = get_user_id_from_token(auth_headers)
        
        for i in range(50):
            session = InterviewSession(
                user_id=user_id,
                job_position_id=job_position.id,
                status="completed",
                duration=30,
                end_time=datetime.now(timezone.utc)
            )
            db.session.add(session)
            db.session.commit()
            
            score = Score(
                session_id=session.id,
                final_interview_score=70 + (i % 30)
            )
            db.session.add(score)
            db.session.commit()

    response = client.get("/dashboard/stats", headers=auth_headers)

    assert response.status_code == 200
    data = response.json
    assert data["completed_sessions_this_week"] == 50
    assert 0 <= data["weekly_avg_interview_score"] <= 100