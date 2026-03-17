import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from app.db.models import Job
from app.db.session import SessionLocal


def generate_radar_report(min_score: int = 80, days: int = 14, limit: int = 25) -> str:
    db = SessionLocal()

    try:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

        jobs = (
            db.query(Job)
            .filter(Job.status == "new")
            .filter(Job.score.isnot(None))
            .filter(Job.score >= min_score)
            .filter(Job.posted_date.isnot(None))
            .filter(Job.posted_date >= cutoff)
            .order_by(Job.score.desc(), Job.posted_date.desc(), Job.id.desc())
            .limit(limit)
            .all()
        )

        lines: list[str] = []
        lines.append("DAILY JOB RADAR")
        lines.append("=" * 60)
        lines.append(f"Generated: {datetime.now().isoformat()}")
        lines.append(f"Criteria: status=new, score>={min_score}, posted within last {days} days, limit={limit}")
        lines.append("")

        if not jobs:
            lines.append("No jobs matched the radar criteria.")
            return "\n".join(lines)

        for index, job in enumerate(jobs, start=1):
            lines.append(f"{index}. {job.title}")
            lines.append(f"   Company: {job.company}")
            lines.append(f"   Score: {job.score}")
            lines.append(f"   Source: {job.source}")
            lines.append(f"   Posted: {job.posted_date}")
            lines.append(f"   Remote: {job.remote_type}")
            lines.append(f"   Location: {job.location}")
            lines.append(f"   Department: {job.department}")
            lines.append(f"   Type: {job.employment_type}")
            lines.append(f"   URL: {job.url}")
            lines.append("")

        return "\n".join(lines)

    finally:
        db.close()


def save_report_to_file(report_text: str) -> Path:
    reports_dir = Path(PROJECT_ROOT) / "data" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = reports_dir / f"daily_radar_{timestamp}.txt"
    report_path.write_text(report_text, encoding="utf-8")

    return report_path


def main() -> None:
    report_text = generate_radar_report()
    report_path = save_report_to_file(report_text)

    print(report_text)
    print("")
    print(f"Saved report to: {report_path}")


if __name__ == "__main__":
    main()
