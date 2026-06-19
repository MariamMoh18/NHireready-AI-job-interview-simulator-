from datetime import datetime
from sqlalchemy import JSON

from . import db



class InterviewSession(db.Model):
    __tablename__ = "interview_session"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    job_position_id = db.Column(db.Integer, db.ForeignKey("job_position.id"), nullable=False)
    ai_model_id = db.Column(db.Integer, db.ForeignKey("ai_model.id"))

    start_time = db.Column(db.DateTime, default=datetime.utcnow)
    end_time = db.Column(db.DateTime)
    duration = db.Column(db.Integer)

    status = db.Column(db.String(20), default="in_progress")
    analysis_results = db.Column(db.JSON)
    master_baseline = db.Column(JSON, nullable=True)


    session_type = db.Column(db.String(20), default="standard")
    max_questions = db.Column(db.Integer, default=10)

    questions = db.relationship(
        "InterviewQuestion",
        backref="interview_session",
        lazy=True,
        cascade="all, delete-orphan"
    )

    answers = db.relationship(
        "Answer",
        backref="session",
        lazy=True,
        cascade="all, delete-orphan"
    )
    
    score = db.relationship(
    "Score",
    backref="session",
    uselist=False,
    cascade="all, delete-orphan"
)

    def __init__(self, **kwargs):
        super(InterviewSession, self).__init__(**kwargs)

        session_question_map = {
            "quick": 5,
            "standard": 10,
            "full": 15
        }

        if not self.max_questions:
            self.max_questions = session_question_map.get(
                self.session_type,
                10
            )


class InterviewQuestion(db.Model):
    __tablename__ = "interview_question"
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(
        db.Integer,
        db.ForeignKey("interview_session.id"),
        nullable=True
    )

    question_text = db.Column(db.Text, nullable=False)
    difficulty = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    answers = db.relationship(
        "Answer",
        backref="question",
        lazy=True,
        cascade="all, delete-orphan"
    )


class Answer(db.Model):
    __tablename__ = "answer"
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(
        db.Integer,
        db.ForeignKey("interview_session.id"),
        nullable=False
    )

    question_id = db.Column(
        db.Integer,
        db.ForeignKey("interview_question.id"),
        nullable=False
    )

    answer_text = db.Column(db.Text)
    duration = db.Column(db.Integer)
    media_status = db.Column(db.String(20), nullable=True)

    facial_confidence = db.Column(db.Float)
    eye_contact_percentage = db.Column(db.Float)
    stress_level = db.Column(db.Float)
    engagement_score = db.Column(db.Float)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    feedback = db.relationship(
        "Feedback",
        backref="answer",
        uselist=False,
        cascade="all, delete-orphan"
    )


class Feedback(db.Model):
    __tablename__ = "feedback"
    id = db.Column(db.Integer, primary_key=True)
    answer_id = db.Column(db.Integer, db.ForeignKey("answer.id"), nullable=False)
    strengths = db.Column(db.Text)
    weaknesses = db.Column(db.Text)
    suggestions = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
