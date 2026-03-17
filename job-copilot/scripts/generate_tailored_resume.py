import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from app.db.models import Job
from app.db.session import SessionLocal
from app.services.resume_generator import detect_job_family, generate_tailored_resume


def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: python scripts/generate_tailored_resume.py <profile_id> <job_id>")
        sys.exit(1)

    profile_id = int(sys.argv[1])
    job_id = int(sys.argv[2])

    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            print(f"Job not found: {job_id}")
            sys.exit(1)

        family_result = detect_job_family(job)
        print(f"Detected job family: {family_result.family} (confidence={family_result.confidence})")
        print("")

        tailored_resume = generate_tailored_resume(
            db=db,
            profile_id=profile_id,
            job_id=job_id,
        )

        print(f"Fit Score: {tailored_resume.fit_score}")
        print(f"Fit Level: {tailored_resume.fit_level}")
        print("Fit Notes:")
        print(tailored_resume.fit_notes or "")
        print("")

        if tailored_resume.fit_level == "weak":
            print("WARNING: Resume fit is weak. Review job requirements and consider improving your profile or tailoring further.")
            print("")

        print(f"Created tailored resume ID: {tailored_resume.id}")
        print("=" * 80)
        print(tailored_resume.full_markdown or "")
    finally:
        db.close()


if __name__ == "__main__":
    main()
