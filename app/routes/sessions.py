import os
import threading
import uuid
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from flask import current_app, request
from flask.views import MethodView
from flask_jwt_extended import get_jwt_identity, jwt_required
from flask_smorest import Blueprint, abort

from ..Mind.graph import build_graph
from ..models import (
    AIModel,
    Answer,
    InterviewQuestion,
    InterviewSession,
    JobPosition,
    db,
)
from ..schemas import (
    AnswerDetailSchema,
    AnswerFinalizeResponseSchema,
    AnswerFinalizeSchema,
    AnswerStartResponseSchema,
    AnswerStartSchema,
    SessionAnswersListSchema,
    SessionCompleteResponseSchema,
    SessionCreateSchema,
    SessionDeleteResponseSchema,
    SessionListSchema,
    SessionQuestionResponseSchema,
    SessionQuestionsListSchema,
    SessionSchema,
)
from ..services.feedback_generator import FeedbackGenerator
from ..services.scoring_service import ScoringSystem

sessions_bp = Blueprint(
    "sessions",
    __name__,
    url_prefix="/sessions",
    description="Operations on interview sessions",
)

interview_graph = build_graph()

# Force no-cache on every response from this blueprint.
@sessions_bp.after_request
def _no_cache(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# =========================
# HELPERS
# =========================

def _get_session(session_id: int, user_id: int):
    session = db.session.get(InterviewSession, session_id)
    if not session or session.user_id != user_id:
        abort(404, message="Session not found")
    return session


def _require_active(session):
    if session.status != "in_progress":
        abort(409, message="Session is not active")


_ALLOWED_MEDIA_EXTS = {".mp4", ".mov", ".webm", ".m4a", ".wav", ".aac", ".3gp", ".mkv"}


def _run_media_analysis(path: str) -> dict:
    """Transcribe + facial-analyze a recorded answer clip.

    The heavy ML deps (whisper, mediapipe, torch) are imported lazily here so
    this module stays importable without them — and tests monkeypatch this
    function directly. Returns {"transcript", "duration", "metrics"}, where
    `metrics` is the VideoProcessor result (may be {"error": ...}).
    """
    from ..services.model_registry import get_stt_service, get_video_processor

    stt_result = get_stt_service().transcribe_file(path)
    transcript = (stt_result.text or "").strip()
    duration = stt_result.segments[-1].end if stt_result.segments else None

    # Facial analysis is best-effort: if the CV stack is missing or fails
    # (model load / env issue), keep the transcript and surface a warning.
    processor = get_video_processor()
    if processor is None:
        metrics = {"error": "CV dependencies not installed (opencv, mediapipe, torch)"}
    else:
        try:
            metrics = processor.process_video(path, None)
        except Exception as e:  # noqa: BLE001
            metrics = {"error": f"facial analysis failed: {e}"}

    return {"transcript": transcript, "duration": duration, "metrics": metrics}


def _process_media_async(app, answer_id, temp_path):
    with app.app_context():
        try:
            analysis = _run_media_analysis(temp_path)
            transcript = analysis.get("transcript") or ""
            duration = analysis.get("duration")
            metrics = analysis.get("metrics") or {}
            answer = db.session.get(Answer, answer_id)
            if answer is None:
                return
            answer.answer_text = transcript
            if duration is not None:
                answer.duration = int(duration)
            if isinstance(metrics, dict) and "error" not in metrics:
                answer.facial_confidence = metrics.get("confidence")
                answer.eye_contact_percentage = metrics.get("eye_contact_score")
                answer.stress_level = metrics.get("stress")
                answer.engagement_score = metrics.get("engagement")
            answer.media_status = "done"
            db.session.commit()
        except Exception as e:
            import traceback
            db.session.rollback()
            ans = db.session.get(Answer, answer_id)
            if ans is not None:
                ans.media_status = "error"
                db.session.commit()
            app.logger.error(
                "async media processing failed for answer %s: %s\n%s",
                answer_id, e, traceback.format_exc(),
            )
        finally:
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass


# =========================
# SESSION CREATE + LIST
# =========================

@sessions_bp.route("")
class SessionResource(MethodView):

    @jwt_required()
    @sessions_bp.arguments(SessionCreateSchema)
    @sessions_bp.response(201, SessionSchema)
    def post(self, data):
        user_id = int(get_jwt_identity())

        job = db.session.get(JobPosition, data["position_id"])
        if not job:
            abort(404, message="Job position not found")

        latest_model = AIModel.query.order_by(AIModel.created_at.desc()).first()

        session = InterviewSession(
            user_id=user_id,
            job_position_id=job.id,
            ai_model_id=latest_model.id if latest_model else None,
            status="in_progress",
            session_type=data.get("session_type", "standard"),
            max_questions=data.get("max_questions", 10),
        )

        db.session.add(session)
        db.session.commit()

        return session

    @jwt_required()
    @sessions_bp.response(200, SessionListSchema)
    def get(self):
        user_id = int(get_jwt_identity())

        sessions = (
            InterviewSession.query
            .filter_by(user_id=user_id)
            .order_by(InterviewSession.start_time.desc())
            .all()
        )

        return {"sessions": sessions}


# =========================
# SESSION DETAIL
# =========================

@sessions_bp.route("/<int:session_id>")
class SessionDetail(MethodView):

    @jwt_required()
    @sessions_bp.response(200, SessionDeleteResponseSchema)
    def delete(self, session_id):
        user_id = int(get_jwt_identity())
        session = _get_session(session_id, user_id)

        db.session.delete(session)
        db.session.commit()

        return {"status": "success", "session_id": session_id}


# =========================
# NEXT QUESTION
# =========================

@sessions_bp.route("/<int:session_id>/questions/next")
class SessionNextQuestion(MethodView):

    @jwt_required()
    @sessions_bp.response(200, SessionQuestionResponseSchema)
    def post(self, session_id):
        user_id = int(get_jwt_identity())
        session = _get_session(session_id, user_id)
        _require_active(session)

        # How many questions have already been asked in this session.
        existing = (
            InterviewQuestion.query
            .filter_by(session_id=session.id)
            .count()
        )

        # The interview is over once we've reached the configured limit.
        if existing >= session.max_questions:
            return {
                "session_id": session.id,
                "question_id": None,
                "question_text": "",
                "question_count": existing,
                "is_finished": True,
            }

        # Rebuild the conversation so the graph can avoid repeats and adapt to
        # the stage: order questions by id and interleave their answers.
        prior_questions = (
            InterviewQuestion.query
            .filter_by(session_id=session.id)
            .order_by(InterviewQuestion.id.asc())
            .all()
        )

        messages = []
        for q in prior_questions:
            messages.append({"role": "assistant", "content": q.question_text})
            answer = (
                Answer.query
                .filter_by(session_id=session.id, question_id=q.id)
                .order_by(Answer.id.asc())
                .first()
            )
            if answer and answer.answer_text:
                messages.append({"role": "user", "content": answer.answer_text})

        # Job context so questions are tailored to the chosen position.
        job = session.job_position
        job_title = job.title if job else "General Position"
        job_skills = [s.name for s in job.skills] if job and job.skills else []
        job_level = (
            (session.user.experience_level if session.user else None)
            or (job.level if job else None)
            or ""
        )

        state = {
            "session_id": session.id,
            "messages": messages,
            "question_count": existing,
            "max_questions": session.max_questions,
            "is_finished": False,
            "job_title": job_title,
            "job_level": job_level,
            "job_skills": job_skills,
        }

        try:
            result = interview_graph.invoke(state)
            state.update(result)
            current_question = (state.get("current_question") or "").strip()
            if not current_question:
                raise ValueError("Missing generated question")
        except Exception:
            abort(
                503,
                message="Couldn't generate the next question. Please try again.",
            )

        question = InterviewQuestion(
            session_id=session.id,
            question_text=current_question,
        )

        db.session.add(question)
        db.session.commit()

        return {
            "session_id": session.id,
            "question_id": question.id,
            "question_text": question.question_text,
            # Count AFTER saving the new question, for the client's progress UI.
            "question_count": existing + 1,
            "is_finished": False,
        }


# =========================
# QUESTIONS LIST
# =========================

@sessions_bp.route("/<int:session_id>/questions")
class SessionQuestions(MethodView):

    @jwt_required()
    @sessions_bp.response(200, SessionQuestionsListSchema)
    def get(self, session_id):
        user_id = int(get_jwt_identity())
        _get_session(session_id, user_id)

        questions = InterviewQuestion.query.filter_by(
            session_id=session_id
        ).order_by(InterviewQuestion.id.asc()).all()

        return {"questions": questions}


# =========================
# ANSWERS
# =========================

@sessions_bp.route("/<int:session_id>/answers")
class SessionAnswers(MethodView):

    @jwt_required()
    @sessions_bp.response(200, SessionAnswersListSchema)
    def get(self, session_id):
        user_id = int(get_jwt_identity())
        _get_session(session_id, user_id)

        return {
            "answers": Answer.query.filter_by(session_id=session_id)
            .order_by(Answer.created_at.asc())
            .all()
        }

    @jwt_required()
    @sessions_bp.arguments(AnswerStartSchema)
    @sessions_bp.response(201, AnswerStartResponseSchema)
    def post(self, data, session_id):
        user_id = int(get_jwt_identity())
        session = _get_session(session_id, user_id)
        _require_active(session)

        question_id = data.get("question_id")

        if question_id:
            # Ensure the question actually belongs to this session.
            question = InterviewQuestion.query.filter_by(
                id=question_id, session_id=session.id
            ).first()
            if not question:
                abort(404, message="Question not found in this session")
        else:
            question = InterviewQuestion.query.filter_by(
                session_id=session.id
            ).order_by(InterviewQuestion.id.desc()).first()

            if not question:
                abort(400, message="No active question")

            question_id = question.id

        answer = Answer(
            session_id=session.id,
            question_id=question_id,
            answer_text=data.get("answer_text"),
        )
        db.session.add(answer)
        db.session.commit()

        return {
            "status": "success",
            "session_id": session.id,
            "answer_id": answer.id,
            "question_id": question_id,
        }


# =========================
# ANSWER MEDIA (video/audio) — Phase 2
# =========================

@sessions_bp.route("/<int:session_id>/answers/<int:answer_id>/media")
class SessionAnswerMedia(MethodView):

    @jwt_required()
    def post(self, session_id, answer_id):
        user_id = int(get_jwt_identity())
        session = _get_session(session_id, user_id)

        answer = db.session.get(Answer, answer_id)
        if not answer or answer.session_id != session.id:
            abort(404, message="Answer not found in this session")

        file = request.files.get("file")
        if file is None or not file.filename:
            abort(400, message="No media file uploaded (form field 'file')")

        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in _ALLOWED_MEDIA_EXTS:
            abort(400, message=f"Unsupported media type '{ext}'")

        upload_dir = current_app.config.get("UPLOAD_FOLDER", "uploads")
        os.makedirs(upload_dir, exist_ok=True)
        temp_path = os.path.join(
            upload_dir, f"answer_{answer_id}_{uuid.uuid4().hex}{ext}"
        )

        file.save(temp_path)
        answer.media_status = "processing"
        db.session.commit()
        app = current_app._get_current_object()
        threading.Thread(
            target=_process_media_async, args=(app, answer.id, temp_path), daemon=True
        ).start()
        return {"answer_id": answer.id, "media_status": "processing"}, 202


@sessions_bp.route("/<int:session_id>/answers/<int:answer_id>/media/status")
class SessionAnswerMediaStatus(MethodView):

    @jwt_required()
    def get(self, session_id, answer_id):
        user_id = int(get_jwt_identity())
        session = _get_session(session_id, user_id)
        answer = db.session.get(Answer, answer_id)
        if not answer or answer.session_id != session.id:
            abort(404, message="Answer not found in this session")
        return {
            "answer_id": answer.id,
            "media_status": answer.media_status,
            "metrics": {
                "facial_confidence": answer.facial_confidence,
                "eye_contact_percentage": answer.eye_contact_percentage,
                "stress_level": answer.stress_level,
                "engagement_score": answer.engagement_score,
            },
        }


# =========================
# FINALIZE ANSWER
# =========================

@sessions_bp.route("/<int:session_id>/answers/<int:answer_id>/finalize")
class SessionAnswerFinalize(MethodView):

    @jwt_required()
    @sessions_bp.arguments(AnswerFinalizeSchema)
    @sessions_bp.response(200, AnswerFinalizeResponseSchema)
    def post(self, data, session_id, answer_id):
        user_id = int(get_jwt_identity())
        session = _get_session(session_id, user_id)

        answer = db.session.get(Answer, answer_id)
        if not answer or answer.session_id != session.id:
            abort(404, message="Answer not found in this session")

        if data.get("generate_feedback", True):
            # Pass behavioral metrics (mapped to the keys FeedbackGenerator
            # expects) when a video answer produced them; text answers pass None.
            behavioral_results = None
            if answer.facial_confidence is not None:
                behavioral_results = {
                    "avg_eye_contact": answer.eye_contact_percentage,
                    "avg_confidence": answer.facial_confidence,
                    "avg_engagement": answer.engagement_score,
                    "avg_stress": answer.stress_level,
                }
            FeedbackGenerator.generate_and_save(
                answer.id,
                answer.answer_text or "",
                answer.question.question_text if answer.question else "",
                behavioral_results,
            )

        db.session.commit()

        return {
            "status": "success",
            "answer_id": answer.id,
        }


# =========================
# COMPLETE SESSION
# =========================

@sessions_bp.route("/<int:session_id>/complete")
class SessionComplete(MethodView):

    @jwt_required()
    @sessions_bp.response(200, SessionCompleteResponseSchema)
    def post(self, session_id):

        user_id = int(get_jwt_identity())
        session = _get_session(session_id, user_id)
        _require_active(session)

        if any(a.media_status == "processing" for a in session.answers):
            abort(409, message="Some answers are still being analyzed. Please try again in a moment.")

        result = ScoringSystem.process_and_save_final_score(session_id)

        # None signals a genuine scoring failure (e.g. the model was unreachable).
        # Leave the session in_progress and let the client retry, rather than
        # marking it completed with zero scores.
        if result is None:
            abort(503, message="Couldn't score the interview. Please try again.")

        # Per-answer feedback is generated HERE (once, at completion) instead of on
        # every answer submit, so the per-question wait stays short. Idempotent:
        # only answers that don't already have feedback are processed.
        for answer in session.answers:
            if answer.feedback is not None:
                continue
            behavioral_results = None
            if answer.facial_confidence is not None:
                behavioral_results = {
                    "avg_eye_contact": answer.eye_contact_percentage,
                    "avg_confidence": answer.facial_confidence,
                    "avg_engagement": answer.engagement_score,
                    "avg_stress": answer.stress_level,
                }
            FeedbackGenerator.generate_and_save(
                answer.id,
                answer.answer_text or "",
                answer.question.question_text if answer.question else "",
                behavioral_results,
            )

        session.status = "completed"
        session.end_time = datetime.utcnow()
        db.session.commit()

        return {
            "session_id": session.id,
            "status": "success",
            "final_interview_score": result.get("final_interview_score", 0),
            "technical_score": result.get("technical_score", 0),
            "communication_score": result.get("communication_score", 0),
            "behavioral_score": result.get("behavioral_score", 0),
            "evaluation_confidence": result.get("evaluation_confidence", 0),
        }
