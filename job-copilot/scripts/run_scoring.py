import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from app.db.session import SessionLocal
from app.scoring.scorer import score_all_jobs


def main() -> None:
    db = SessionLocal()
    try:
        scored_count, skipped_count = score_all_jobs(db)
        print(f"Scored jobs: {scored_count}")
        print(f"Skipped jobs: {skipped_count}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
