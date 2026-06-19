from marshmallow import Schema, fields

class SkillSchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str()
    level = fields.Str()

class JobPositionSchema(Schema):
    id = fields.Int(dump_only=True)
    title = fields.Str()
    description = fields.Str()
    skills = fields.List(fields.Nested(SkillSchema))

class JobInterviewContextSchema(Schema):
    job_title = fields.Str()
    description = fields.Str()
    focused_skills = fields.List(fields.Str())
    interview_prompt = fields.Str()