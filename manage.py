# manage.py
from app import create_app
from app.models import db, JobPosition, Skill
from app.utils.job_data import JOB_ROLES

app = create_app()

def populate_jobs():
    with app.app_context():
        # Optional: Clear existing to avoid duplicates
        # db.drop_all() 
        # db.create_all()

        for key, data in JOB_ROLES.items():
            # Check if it exists
            if not JobPosition.query.filter_by(title=data["title"]).first():
                job = JobPosition(
                    title=data["title"],
                    level=data["level"],
                    description=data["description"]
                )
                db.session.add(job)
                db.session.flush() # Get the job.id

                for s in data["skills"]:
                    skill = Skill(name=s["name"], level=s["level"], job_position_id=job.id)
                    db.session.add(skill)
        
        db.session.commit()
        print("[OK] Database populated with Job Roles and Skills.")

if __name__ == "__main__":
    populate_jobs()