import logging
from datetime import datetime, timedelta, timezone

from flask.views import MethodView
from flask_jwt_extended import get_jwt_identity, jwt_required
from flask_smorest import Blueprint, abort
from sqlalchemy import func

from ..models import InterviewSession, Score, db

logger = logging.getLogger(__name__)

dashboard_bp = Blueprint(
    "dashboard",
    __name__,
    url_prefix="/dashboard",
    description="Dashboard and user analytics endpoints",
)


@dashboard_bp.route("/stats", methods=["GET"])
class DashboardStats(MethodView):
    """User dashboard statistics endpoint"""

    @jwt_required()
    def get(self):
        """Get user's dashboard statistics"""
        try:
            user_id = int(get_jwt_identity())
            one_week_ago = datetime.now(timezone.utc) - timedelta(days=7)

            # Query average score for completed sessions this week
            avg_score = (
                db.session.query(func.avg(Score.final_interview_score))
                .join(InterviewSession, InterviewSession.id == Score.session_id)
                .filter(
                    InterviewSession.user_id == user_id,
                    InterviewSession.status == "completed",
                    InterviewSession.end_time >= one_week_ago,
                )
                .scalar()
            ) or 0

            # Query total practice time for this week (FIXED: added week filter)
            total_time = (
                db.session.query(func.sum(InterviewSession.duration))
                .filter(
                    InterviewSession.user_id == user_id,
                    InterviewSession.status == "completed",
                    InterviewSession.end_time >= one_week_ago,  # ADD THIS LINE
                )
                .scalar()
            ) or 0

            # Query completed sessions count this week
            total_sessions = (
                db.session.query(func.count(InterviewSession.id))
                .filter(
                    InterviewSession.user_id == user_id,
                    InterviewSession.status == "completed",
                    InterviewSession.end_time >= one_week_ago,
                )
                .scalar()
            ) or 0

            # Determine motivational message based on performance
            if avg_score >= 80:
                status_message = "Excellent! You're mastering interviews 🔥"
            elif avg_score >= 60:
                status_message = "Great progress — your interview performance is improving 🚀"
            elif avg_score >= 40:
                status_message = "Good effort! Keep practicing to boost your score 💪"
            else:
                status_message = "Just getting started — practice makes perfect 📈"

            logger.info(f"Dashboard stats retrieved for user {user_id}")

            return {
                "weekly_avg_interview_score": round(float(avg_score), 1),
                "total_practice_minutes": int(total_time or 0),
                "completed_sessions_this_week": int(total_sessions or 0),
                "status_message": status_message,
            }, 200

        except Exception as e:
            logger.error(f"Dashboard stats failed: {str(e)}", exc_info=True)
            abort(500, message="Failed to fetch dashboard statistics")