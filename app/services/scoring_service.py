import os
import json
import logging
import re
from langchain_openai import ChatOpenAI
from app.models import InterviewSession, Score, db


class ScoringSystem:

    @staticmethod
    def process_and_save_final_score(session_id):
        try:
            db.session.expire_all()
            session = db.session.get(InterviewSession, session_id)

            if not session or not session.answers:
                logging.warning(f"No answers for session {session_id}. Returning zero scores.")

                return {
                    "technical_score": 0,
                    "communication_score": 0,
                    "final_interview_score": 0,
                    "behavioral_score": 0,
        "evaluation_confidence": 0,
    }

            answers = session.answers
            count = len(answers)

            # ✅ FIX 1: correct zero-check (you had broken count logic before)
            if count == 0:
                logging.warning("Session has zero answers.")
                return None

            logging.info(f"Processing {count} answers for session {session_id}")

            # -------------------------
            # 1. Behavioral aggregation
            # -------------------------
            avg_eye = sum(a.eye_contact_percentage or 0 for a in answers) / count
            avg_conf = sum(a.facial_confidence or 0 for a in answers) / count
            avg_stress = sum(a.stress_level or 0 for a in answers) / count
            avg_engagement = sum(a.engagement_score or 0 for a in answers) / count

            behavioral_score = (
                avg_eye * 0.3 +
                avg_conf * 0.25 +
                avg_engagement * 0.25 +
                (100 - avg_stress) * 0.2
            )

            video_metrics = {
                "avg_eye_contact": round(avg_eye, 2),
                "avg_confidence": round(avg_conf, 2),
                "avg_stress": round(avg_stress, 2),
                "avg_engagement": round(avg_engagement, 2),
            }

            # -------------------------
            # 2. Evaluation Confidence (FIXED LOGIC)
            # -------------------------
            avg_transcript_length = sum(
                len(a.answer_text or "") for a in answers
            ) / count

            expected_min_length = max(150, session.max_questions * 25)

            length_score = min(100, (avg_transcript_length / expected_min_length) * 100)
            coverage_score = min(100, (count / session.max_questions) * 100)

            variance_penalty = abs(avg_conf - avg_engagement)

            evaluation_confidence = (
                length_score * 0.45 +
                coverage_score * 0.35 +
                (100 - variance_penalty) * 0.20
            )

            evaluation_confidence = max(0, min(100, evaluation_confidence))

            # -------------------------
            # 3. Transcript
            # -------------------------
            full_transcript = "\n".join(
                f"Q: {(a.question.question_text if a.question else 'Question')} | A: {(a.answer_text or '')}"
                for a in answers
            )

            # ✅ FIX 2: clean job_description bug
            job_description = getattr(session.job_position, "description", "General Position")

            # -------------------------
            # 4. LLM scoring
            # -------------------------
            scores = ScoringSystem.calculate_final_session_score(
                video_metrics,
                full_transcript,
                job_description,
            )

            # LLM scoring failed (exception or unparseable response). Do NOT
            # persist a zero Score or mark the session completed — signal the
            # failure so the caller can keep the session in_progress for retry.
            if scores is None:
                return None

            # -------------------------
            # 5. Save Score (SESSION LEVEL)
            # -------------------------
            score_entry = Score.query.filter_by(session_id=session.id).first()

            if not score_entry:
                score_entry = Score(session_id=session.id)
                db.session.add(score_entry)

            score_entry.technical_score = scores.get("technical_score", 0)
            score_entry.communication_score = scores.get("communication_score", 0)
            score_entry.final_interview_score = scores.get("final_interview_score", 0)
            score_entry.behavioral_score = round(behavioral_score, 2)
            score_entry.evaluation_confidence = round(evaluation_confidence, 2)

            # -------------------------
            # 6. SESSION UPDATE
            # -------------------------
            session.status = "completed"

            session.analysis_results = {
                "behavioral_summary": video_metrics,
                "behavioral_score": round(behavioral_score, 2),
                "evaluation_confidence": round(evaluation_confidence, 2)
            }

            db.session.commit()

            logging.info(f"Final score saved for session {session_id}")

            return scores

        except Exception as error:
            # Any unexpected failure → signal a retryable error (no partial save).
            logging.error(f"Scoring error: {error}")
            return None

    # -------------------------
    # LLM SCORING
    # -------------------------
    @staticmethod
    def calculate_final_session_score(video_metrics, transcript, job_description):

        llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0.4,
            api_key=os.environ.get("OPENAI_API_KEY")
        )

        prompt = f"""
You are an interview evaluation assistant.

ROLE:
{job_description}

TRANSCRIPT:
{transcript}

BEHAVIORAL SIGNALS:
- Eye Contact: {video_metrics['avg_eye_contact']}%
- Facial Confidence: {video_metrics['avg_confidence']}%
- Stress Level: {video_metrics['avg_stress']}%
- Engagement: {video_metrics['avg_engagement']}%

Return STRICT JSON:
{{
    "technical_score": <0-100>,
    "communication_score": <0-100>,
    "final_interview_score": <0-100>
}}
"""

        try:
            response_obj = llm.invoke(prompt)
            content = response_obj.content.strip()

            match = re.search(r"\{.*\}", content, re.DOTALL)
            if not match:
                raise ValueError("No JSON found")

            return json.loads(match.group(0))

        except Exception as error:
            # Signal failure (None) instead of fabricating zero scores, so the
            # session is not marked completed with junk data.
            logging.error(f"LLM scoring error: {error}")
            return None