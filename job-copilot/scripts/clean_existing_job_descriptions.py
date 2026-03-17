import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from app.db.models import Job
from app.db.session import SessionLocal
from app.services.text_cleaner import clean_job_description


def main() -> None:
    db = SessionLocal()
    updated_count = 0

    try:
        jobs = db.query(Job).filter(Job.description.isnot(None)).all()

        for job in jobs:
            cleaned = clean_job_description(job.description)
            if cleaned and cleaned != job.description:
                job.description = cleaned
                updated_count += 1

        db.commit()
        print(f"Updated descriptions: {updated_count}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
