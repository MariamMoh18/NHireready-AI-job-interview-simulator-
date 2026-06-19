#Creates ONE shared SQLAlchemy instance
#Registers all models

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .user_models import User, TokenBlocklist
from .interview_models import InterviewSession, InterviewQuestion, Answer, Feedback
from .ai_models import AIModel, PromptTemplate
from .scoring_models import Score
from .job_models import JobPosition, Skill