from marshmallow import Schema, fields


class DashboardStatsSchema(Schema):
    weekly_avg_interview_score = fields.Float()
    total_practice_minutes = fields.Int()
    completed_sessions_this_week = fields.Int()
    status_message = fields.Str()