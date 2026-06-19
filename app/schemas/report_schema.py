from marshmallow import Schema, fields

class AnswerStartSchema(Schema):
    question_id = fields.Int()
    answer_text = fields.Str(required=False, load_default=None)

class AnswerStartResponseSchema(Schema):
    status = fields.Str()
    session_id = fields.Int()
    answer_id = fields.Int()
    question_id = fields.Int()

class AnswerFinalizeSchema(Schema):
    generate_feedback = fields.Bool(load_default=True) # Updated from missing

class AnswerFinalizeResponseSchema(Schema):
    status = fields.Str()
    answer_id = fields.Int()

class AnswerDetailSchema(Schema):
    id = fields.Int(dump_only=True)
    question_text = fields.Str()
    answer_text = fields.Str()
    facial_confidence = fields.Float()
    eye_contact_percentage = fields.Float()
    stress_level = fields.Float()
    engagement_score = fields.Float()
    feedback = fields.Dict()

class SessionAnswersListSchema(Schema):
    answers = fields.List(fields.Nested(AnswerDetailSchema))

class AnswerMediaResponseSchema(Schema):
    status = fields.Str()
    answer_id = fields.Int()
    transcript = fields.Str()
    duration = fields.Float(allow_none=True)
    metrics = fields.Dict()
    warning = fields.Str(required=False, allow_none=True)