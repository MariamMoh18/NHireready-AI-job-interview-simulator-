import os
import json
import logging
import re
from langchain_openai import ChatOpenAI
from app.models import db, Feedback

class FeedbackGenerator:

    @staticmethod
    def generate_and_save(answer_id, transcript, question_text, behavioral_results=None, evaluation_confidence=None):

        feedback_data = FeedbackGenerator.generate_behavioral_feedback(
            transcript,
            question_text,
            behavioral_results,
            evaluation_confidence
        )

        try:
            existing_feedback = Feedback.query.filter_by(answer_id=answer_id).first()

            if existing_feedback:
                existing_feedback.strengths = feedback_data.get("strengths")
                existing_feedback.weaknesses = feedback_data.get("weaknesses")
                existing_feedback.suggestions = feedback_data.get("suggestions")
            else:
                new_feedback = Feedback(
                    answer_id=answer_id,
                    strengths=feedback_data.get("strengths"),
                    weaknesses=feedback_data.get("weaknesses"),
                    suggestions=feedback_data.get("suggestions")
                )
                db.session.add(new_feedback)

            db.session.commit()
            logging.info(f"Saved feedback for Answer ID: {answer_id}")
            return True

        except Exception as e:
            db.session.rollback()
            logging.error(f"LLM Feedback Error: {e}")
            return False

    @staticmethod
    def generate_behavioral_feedback(transcript, question_text, results=None, evaluation_confidence=None):

        llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0.4,
            api_key=os.environ.get("OPENAI_API_KEY")
        )

        res = results or {}

        metrics_string = f"""
        - Eye Contact: {res.get('avg_eye_contact', 'N/A')}%
        - Facial Confidence (Calibrated): {res.get('avg_confidence', 'N/A')}%
        - Engagement Level (Calibrated): {res.get('avg_engagement', 'N/A')}%
        - Stress Level (Calibrated): {res.get('avg_stress', 'N/A')}%
        """

        prompt = f"""
You are an expert behavioral interview coach.

IMPORTANT:
- Metrics are CALIBRATED per user baseline.
- Evaluation confidence: {evaluation_confidence or "unknown"}%

Question:
{question_text}

Answer:
{transcript}

Metrics:
{metrics_string}

Each of "strengths", "weaknesses", and "suggestions" MUST be exactly ONE concise sentence (max ~20 words). No lists, bullets, or multiple sentences.

Return STRICT JSON:
{{
    "strengths": "...",
    "weaknesses": "...",
    "suggestions": "..."
}}
"""

        try:
            raw_response = llm.invoke(prompt).content.strip()

            match = re.search(r"\{.*\}", raw_response, re.DOTALL)
            if not match:
                raise ValueError("Invalid JSON response")

            return json.loads(match.group(0))

        except Exception as e:
            logging.error(f"LLM Feedback Error: {e}")
            return {
                "strengths": "Unable to analyze strengths due to processing error.",
                "weaknesses": "Feedback generation was incomplete.",
                "suggestions": "Please retry the analysis for more accurate coaching."
            }
