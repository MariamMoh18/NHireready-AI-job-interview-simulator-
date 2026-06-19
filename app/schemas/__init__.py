from flask_marshmallow import Marshmallow

# 1. Initialize Marshmallow instance
# This is often used for model-to-schema integration
ma = Marshmallow()

# 2. Import all schemas from their respective files
# Note: Using lowercase file names to match the filesystem
from .user_schema import (
    UserSchema,
    UserRegisterSchema,
    UserLoginSchema,
    UserLoginResponseSchema,
    UserUpdateSchema
)
from .job_schema import (
    JobPositionSchema, 
    SkillSchema, 
    JobInterviewContextSchema
)
from .session_schema import (
    SessionSchema,
    SessionCreateSchema,
    SessionListSchema,
    SessionDeleteResponseSchema,
    SessionQuestionResponseSchema,
    SessionQuestionsListSchema,
    SessionCompleteResponseSchema
)
from .report_schema import (
    AnswerStartSchema,
    AnswerStartResponseSchema,
    AnswerFinalizeSchema,
    AnswerFinalizeResponseSchema,
    AnswerDetailSchema,
    SessionAnswersListSchema,
    AnswerMediaResponseSchema
)
from .dashboard_schema import DashboardStatsSchema

# 3. Explicitly define what is available when someone imports from 'app.schemas'
__all__ = [
    "ma",
    "UserSchema",
    "UserRegisterSchema",
    "UserLoginSchema",
    "UserLoginResponseSchema",
    "UserUpdateSchema",
    "JobPositionSchema",
    "SkillSchema",
    "JobInterviewContextSchema",
    "SessionSchema",
    "SessionCreateSchema",
    "SessionListSchema",
    "SessionDeleteResponseSchema",
    "SessionQuestionResponseSchema",
    "SessionQuestionsListSchema",
    "SessionCompleteResponseSchema",
    "AnswerStartSchema",
    "AnswerStartResponseSchema",
    "AnswerFinalizeSchema",
    "AnswerFinalizeResponseSchema",
    "AnswerDetailSchema",
    "SessionAnswersListSchema",
    "AnswerMediaResponseSchema",
    "DashboardStatsSchema"
]
