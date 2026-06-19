from io import BytesIO

from flask import send_file
from flask.views import MethodView
from flask_jwt_extended import get_jwt_identity, jwt_required
from flask_smorest import Blueprint, abort

from ..models import InterviewSession, Score, Answer, db


reports_bp = Blueprint(
    "reports",
    __name__,
    url_prefix="/sessions",
    description="Interview report and export endpoints",
)


def _get_session_for_user(session_id: int) -> InterviewSession:
    user_id = int(get_jwt_identity())
    session = db.session.get(InterviewSession, session_id)

    if not session or session.user_id != user_id:
        abort(404, message="Session not found")

    return session


def _get_final_score(session_id: int) -> Score | None:
    return Score.query.filter_by(session_id=session_id).first()


# =========================
# JSON REPORT ENDPOINT
# =========================

@reports_bp.route("/<int:session_id>/report")
class SessionReport(MethodView):
    @jwt_required()
    def get(self, session_id):
        session = _get_session_for_user(session_id)
        score = _get_final_score(session_id)

        return {
            "session_id": session.id,

            # FINAL SCORES (new system)
            "final_interview_score": score.final_interview_score if score else None,
            "technical_score": score.technical_score if score else None,
            "communication_score": score.communication_score if score else None,
            "behavioral_score": score.behavioral_score if score else None,
            "evaluation_confidence": score.evaluation_confidence if score else None,

            # session-level AI state
            "analysis_results": session.analysis_results,

            # answers breakdown
            "answers": [
                {
                    "question_text": answer.question.question_text if answer.question else None,
                    "answer_text": answer.answer_text,

                    # behavioral metrics (from Answer model)
                    "facial_confidence": answer.facial_confidence,
                    "eye_contact_percentage": answer.eye_contact_percentage,
                    "stress_level": answer.stress_level,
                    "engagement_score": answer.engagement_score,

                    # feedback (LLM generated)
                    "feedback": {
                        "strengths": answer.feedback.strengths if answer.feedback else None,
                        "weaknesses": answer.feedback.weaknesses if answer.feedback else None,
                        "suggestions": answer.feedback.suggestions if answer.feedback else None,
                    },
                }
                for answer in session.answers
            ],
        }


# =========================
# PDF EXPORT 
# =========================

@reports_bp.route("/<int:session_id>/export")
class SessionExport(MethodView):
    @jwt_required()
    def get(self, session_id):
        session = _get_session_for_user(session_id)
        score = _get_final_score(session_id)

        try:
            from reportlab.pdfgen import canvas
            from reportlab.lib.pagesizes import LETTER
        except ModuleNotFoundError:
            abort(501, message="PDF export requires reportlab to be installed.")

        buffer = BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=LETTER)

        # =========================
        # HEADER
        # =========================
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(
            80,
            750,
            f"Interview Report - {session.job_position.title if session.job_position else 'General Position'}",
        )

        pdf.setFont("Helvetica", 11)
        pdf.drawString(80, 730, f"Session ID: {session.id}")
        pdf.drawString(
            80,
            715,
            f"Date: {session.start_time.strftime('%Y-%m-%d %H:%M') if session.start_time else 'N/A'}",
        )

        # =========================
        # FINAL SCORES
        # =========================
        y = 690

        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(80, y, "Final Evaluation Scores:")
        y -= 20

        pdf.setFont("Helvetica", 11)
        pdf.drawString(100, y, f"Final Score: {score.final_interview_score if score else 'N/A'}")
        y -= 15

        pdf.drawString(100, y, f"Technical Score: {score.technical_score if score else 'N/A'}")
        y -= 15

        pdf.drawString(100, y, f"Communication Score: {score.communication_score if score else 'N/A'}")
        y -= 15

        pdf.drawString(100, y, f"Behavioral Score: {score.behavioral_score if score else 'N/A'}")
        y -= 15

        pdf.drawString(100, y, f"Evaluation Confidence: {score.evaluation_confidence if score else 'N/A'}")

        y -= 30

        # =========================
        # ANSWERS BREAKDOWN
        # =========================
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(80, y, "Answers Breakdown:")
        y -= 20

        for index, answer in enumerate(session.answers, start=1):
            question_text = answer.question.question_text if answer.question else "Question unavailable"
            answer_text = answer.answer_text or "No answer"

            pdf.setFont("Helvetica-Bold", 10)
            pdf.drawString(80, y, f"Q{index}: {question_text[:90]}")
            y -= 15

            pdf.setFont("Helvetica", 10)
            pdf.drawString(100, y, f"Answer: {answer_text[:100]}")
            y -= 15

            pdf.drawString(
                100,
                y,
                f"Metrics → Face: {answer.facial_confidence}, Eye: {answer.eye_contact_percentage}, Stress: {answer.stress_level}, Engagement: {answer.engagement_score}",
            )
            y -= 25

            if y < 120:
                pdf.showPage()
                y = 750

        pdf.showPage()
        pdf.save()

        buffer.seek(0)

        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"Interview_Report_{session_id}.pdf",
            mimetype="application/pdf",
        )