from marshmallow import Schema, fields

class SessionSchema(Schema):
    id = fields.Int(dump_only=True)
    user_id = fields.Int(dump_only=True)
    job_position_id = fields.Int()
    status = fields.Str(dump_only=True)
    session_type = fields.Str()
    max_questions = fields.Int()
    start_time = fields.DateTime(dump_only=True)
    end_time = fields.DateTime(dump_only=True)
    duration_minutes = fields.Method("get_duration_minutes")
    overall_score = fields.Method("get_overall_score")

    def get_duration_minutes(self, obj):
        if obj.start_time and obj.end_time:
            seconds = (obj.end_time - obj.start_time).total_seconds()
            return max(0, round(seconds / 60))
        return obj.duration or 0

    def get_overall_score(self, obj):
        return obj.score.final_interview_score if obj.score else None

class SessionCreateSchema(Schema):
    position_id = fields.Int(required=True)
    session_type = fields.Str(load_default="standard") # Updated from missing
    max_questions = fields.Int(load_default=10)        # Updated from missing

class SessionListSchema(Schema):
    sessions = fields.List(fields.Nested(SessionSchema))

class SessionDeleteResponseSchema(Schema):
    status = fields.Str()
    session_id = fields.Int()

class SessionQuestionResponseSchema(Schema):
    session_id = fields.Int()
    question_id = fields.Int(allow_none=True)
    question_text = fields.Str()
    question_count = fields.Int()
    is_finished = fields.Bool()

class SessionQuestionsListSchema(Schema):
    questions = fields.List(fields.Dict())

class SessionCompleteResponseSchema(Schema):
    session_id = fields.Int()
    status = fields.Str()
    final_interview_score = fields.Float()
    technical_score = fields.Float()
    communication_score = fields.Float()
    behavioral_score = fields.Float()
    evaluation_confidence = fields.Float()
