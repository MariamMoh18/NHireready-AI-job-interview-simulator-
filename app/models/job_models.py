from . import db


class JobPosition(db.Model):
    __tablename__ = "job_position"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    level = db.Column(db.String(50))

    skills = db.relationship(
        "Skill",
        backref="job_position",
        lazy=True,
        cascade="all, delete-orphan"
    )

    sessions = db.relationship(
        "InterviewSession",
        backref="job_position",
        lazy=True
    )


class Skill(db.Model):
    __tablename__ = "skill"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    level = db.Column(db.String(50))

    job_position_id = db.Column(
        db.Integer,
        db.ForeignKey("job_position.id"),
        nullable=False
    )