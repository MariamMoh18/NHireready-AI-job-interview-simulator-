import logging

from flask.views import MethodView
from flask_jwt_extended import get_jwt_identity, jwt_required
from flask_smorest import Blueprint, abort

from ..models import InterviewSession, Score, db

logger = logging.getLogger(__name__)

progress_bp = Blueprint(
    "progress",
    __name__,
    url_prefix="/progress",
    description="User progress analytics",
)


def _average(values):
    values = [v for v in values if v is not None]
    if not values:
        return 0
    return round(sum(values) / len(values), 1)


def _practice_minutes(session):
    if not session.start_time or not session.end_time:
        return 0
    minutes = round((session.end_time - session.start_time).total_seconds() / 60)
    return max(0, minutes)


@progress_bp.route("/summary", methods=["GET"])
class ProgressSummary(MethodView):
    """User progress analytics summary endpoint"""

    @jwt_required()
    def get(self):
        """Get user's progress summary"""
        try:
            user_id = int(get_jwt_identity())

            base = (
                db.session.query(InterviewSession, Score)
                .join(Score, Score.session_id == InterviewSession.id)
                .filter(
                    InterviewSession.user_id == user_id,
                    InterviewSession.status == "completed",
                )
            )

            rows = base.all()
            completed_sessions = len(rows)

            final_scores = [score.final_interview_score for _session, score in rows]
            avg_score = _average(final_scores)
            final_scores = [score for score in final_scores if score is not None]
            best_score = round(max(final_scores), 1) if final_scores else 0

            category_averages = {
                "technical": _average(
                    score.technical_score for _session, score in rows
                ),
                "communication": _average(
                    score.communication_score for _session, score in rows
                ),
                "behavioral": _average(
                    score.behavioral_score for _session, score in rows
                ),
            }

            weakest_category = None
            if completed_sessions:
                ordered_categories = [
                    ("Technical", category_averages["technical"]),
                    ("Communication", category_averages["communication"]),
                    ("Behavioral", category_averages["behavioral"]),
                ]
                weakest_category = min(ordered_categories, key=lambda item: item[1])[0]

            total_practice_minutes = sum(
                _practice_minutes(session) for session, _score in rows
            )

            recent_rows = (
                base.order_by(InterviewSession.start_time.desc())
                .limit(10)
                .all()
            )
            trend = []
            for session, score in reversed(recent_rows):
                trend.append({
                    "session_id": session.id,
                    "date": session.start_time.isoformat()
                    if session.start_time
                    else None,
                    "job_title": session.job_position.title
                    if session.job_position
                    else None,
                    "session_type": session.session_type,
                    "final_score": score.final_interview_score,
                    "technical_score": score.technical_score,
                    "communication_score": score.communication_score,
                    "behavioral_score": score.behavioral_score,
                })

            logger.info(f"Progress summary retrieved for user {user_id}")

            return {
                "avg_score": avg_score,
                "best_score": best_score,
                "completed_sessions": completed_sessions,
                "total_practice_minutes": int(total_practice_minutes),
                "category_averages": category_averages,
                "weakest_category": weakest_category,
                "trend": trend,
            }, 200

        except Exception as e:
            logger.error(f"Progress summary failed: {str(e)}", exc_info=True)
            abort(500, message="Failed to fetch progress summary")
