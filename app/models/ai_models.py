from datetime import datetime
from . import db


class AIModel(db.Model):
    __tablename__ = "ai_model"
    id = db.Column(db.Integer, primary_key=True)
    model_name = db.Column(db.String(100), nullable=False)
    version = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    sessions = db.relationship("InterviewSession", backref="ai_model", lazy=True)
    prompt_templates = db.relationship("PromptTemplate", backref="ai_model", lazy=True)


class PromptTemplate(db.Model):
    __tablename__ = "prompt_template"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    template_text = db.Column(db.Text, nullable=False)
    version = db.Column(db.String(20), default="1.0")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    ai_model_id = db.Column(db.Integer, db.ForeignKey("ai_model.id"), nullable=False)