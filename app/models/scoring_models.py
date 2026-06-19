from datetime import datetime
from . import db


class Score(db.Model):
    __tablename__ = "score"
    id = db.Column(db.Integer, primary_key=True)

    session_id = db.Column(
        db.Integer,
        db.ForeignKey("interview_session.id"),
        nullable=False,
        unique=True
    )

    technical_score = db.Column(db.Float)
    communication_score = db.Column(db.Float)
    behavioral_score = db.Column(db.Float)

    evaluation_confidence = db.Column(db.Float)
    final_interview_score = db.Column(db.Float)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)