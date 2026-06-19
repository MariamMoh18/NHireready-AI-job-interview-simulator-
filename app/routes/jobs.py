import logging
import random
from flask.views import MethodView
from flask_jwt_extended import jwt_required
from flask_smorest import Blueprint, abort
from sqlalchemy import func

from ..models import JobPosition, db, Skill
from ..schemas import JobPositionSchema, SkillSchema, JobInterviewContextSchema

logger = logging.getLogger(__name__)

jobs_bp = Blueprint(
    "Jobs",
    __name__,
    url_prefix="/api/jobs",
    description="Operations on job positions"
)


@jobs_bp.route("/")
class JobPositionsList(MethodView):
    @jobs_bp.response(200, JobPositionSchema(many=True))
    def get(self):
        """Get all available job positions for the user to choose from"""
        positions = JobPosition.query.all()
        logger.info(f"Retrieved {len(positions)} job positions")
        return positions


@jobs_bp.route("/<int:job_id>")
class JobPositionDetail(MethodView):
    @jobs_bp.response(200, JobPositionSchema)
    def get(self, job_id):
        """Get details of a specific job and its full skill list"""
        job = db.session.get(JobPosition, job_id)
        if not job:
            logger.warning(f"Job position {job_id} not found")
            abort(404, message="Job position not found.")
        
        logger.info(f"Retrieved job position {job_id}")
        return job


@jobs_bp.route("/<int:job_id>/interview-context")
class JobInterviewContext(MethodView):
    @jwt_required()
    @jobs_bp.response(200, JobInterviewContextSchema)
    def get(self, job_id):
        """
        Returns formatted job context and focused skills for interview.
        Randomly selects 5-7 skills to keep interview focused.
        """
        job = db.session.get(JobPosition, job_id)
        if not job:
            logger.warning(f"Job position {job_id} not found for interview context")
            abort(404, message="Job position not found")
        
        # Validate skills exist
        if not job.skills:
            logger.warning(f"Job position {job_id} has no skills defined")
            abort(400, message="Job position has no skills defined")
        
        # Format all skills
        all_skills = [f"{s.name} ({s.level})" for s in job.skills]

        # Select up to 7 skills, but never more than available
        num_skills_to_select = min(7, len(all_skills))

        focused_skills = random.sample(all_skills, num_skills_to_select)
        
        logger.info(f"Generated interview context for job {job_id} with {len(focused_skills)} skills")
        
        return {
            "job_title": job.title,
            "description": job.description,
            "focused_skills": focused_skills,
            "interview_prompt": f"The candidate is applying for {job.title}. "
                                f"Focus your questions on: {', '.join(focused_skills)}."
        }