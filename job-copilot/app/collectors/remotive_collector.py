import hashlib
from datetime import datetime
from typing import Any

from app.services.text_cleaner import clean_job_description

import requests
from sqlalchemy.orm import Session

from app.db.models import Job, CollectorRun
from app.db.session import SessionLocal
from app.services.contact_extractor import extract_contact_email_from_text

def hash_url(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()

def parse_remotive_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    value = value.strip()
    if not value:
        return None
    try:
        if value.endswith("Z"):
            value = value.replace("Z", "+00:00")
        return datetime.fromisoformat(value)
    except ValueError:
        return None

def fetch_remotive_jobs(category: str | None = None, limit: int | None = None) -> list[dict[str, Any]]:
    api_url = "https://remotive.com/api/remote-jobs"
    params: dict[str, Any] = {}
    if category:
        params["category"] = category
    if limit is not None:
        params["limit"] = limit
    response = requests.get(api_url, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()
    jobs = data.get("jobs", [])
    if isinstance(jobs, list):
        print(f"remotive: API returned {len(jobs)} job(s) for category={category!r}")
        return jobs
    print(f"remotive: unexpected response shape for category={category!r}")
    return []

def normalize_remote_type(location_text: str | None, description_text: str | None) -> str:
    location = (location_text or "").strip().lower()
    description = (description_text or "").strip().lower()
    remote_location_keywords = [
        "remote", "work from home", "distributed", "anywhere", "telecommute", "home-based", "worldwide", "global"
    ]
    hybrid_location_keywords = [
        "hybrid", "flexible hybrid", "partially remote"
    ]
    onsite_location_keywords = [
        "on-site", "onsite", "in office", "in-office", "office-based"
    ]
    if any(keyword in location for keyword in hybrid_location_keywords):
        return "hybrid"
    if any(keyword in location for keyword in remote_location_keywords):
        return "remote"
    if any(keyword in location for keyword in onsite_location_keywords):
        return "onsite"
    hybrid_description_keywords = [
        "hybrid", "flexible hybrid", "partially remote", "split between home and office", "split time between"
    ]
    remote_description_keywords = [
        "fully remote", "this is a remote role", "remote role", "remote-first", "work from home", "distributed team", "remote position", "anywhere in the"
    ]
    onsite_description_keywords = [
        "this is an onsite role", "this is an on-site role", "in-office role", "office-based role", "must work from office", "required to be in office"
    ]
    if any(keyword in description for keyword in hybrid_description_keywords):
        return "hybrid"
    if any(keyword in description for keyword in remote_description_keywords):
        return "remote"
    if any(keyword in description for keyword in onsite_description_keywords):
        return "onsite"
    if "must be located" in description or "must reside in" in description:
        return "remote" if "remote" in location else "unknown"
    if "relocation" in description:
        return "onsite"
    return "unknown"

def save_remotive_jobs(category: str):
    jobs = fetch_remotive_jobs(category=category)
    db: Session = SessionLocal()
    inserted_count = 0
    skipped_count = 0
    failed_jobs = []
    run_record = CollectorRun(
        source="remotive",
        started_at=datetime.utcnow(),
        status="running",
        jobs_fetched=len(jobs),
        jobs_inserted=0,
        jobs_skipped=0,
        error_message=None
    )
    db.add(run_record)
    db.commit()
    for job in jobs:
        try:
            source_job_id = job.get("id")
            company_name = job.get("company_name") or "Unknown Company"
            title = job.get("title") or "Unknown Title"
            job_url = job.get("url")
            posted_date = parse_remotive_datetime(job.get("publication_date"))
            location_name = job.get("candidate_required_location")
            department = job.get("category")
            employment_type = job.get("job_type")
            description = job.get("description")
            if isinstance(description, str) and description.strip():
                description = clean_job_description(description)
            contact_email = extract_contact_email_from_text(description)
            remote_type = normalize_remote_type(location_name, description)
            if not source_job_id or not job_url:
                skipped_count += 1
                continue
            url_hash = hash_url(job_url)
            existing_job = db.query(Job).filter(
                Job.source == "remotive",
                Job.source_job_id == str(source_job_id)
            ).first()
            if not existing_job:
                existing_job = db.query(Job).filter(Job.url_hash == url_hash).first()
            def normalize_field(val):
                return (val or "").strip().lower()
            duplicate_group_key = f"{normalize_field(company_name)}|{normalize_field(title)}|{normalize_field(location_name)}"
            if existing_job:
                existing_job.duplicate_group_key = duplicate_group_key
                db.commit()
                skipped_count += 1
                continue
            new_job = Job(
                company=company_name,
                title=title,
                location=location_name,
                remote_type=remote_type,
                department=department,
                team=None,
                employment_type=employment_type,
                contact_email=contact_email,
                salary_min=None,
                salary_max=None,
                description=description,
                url=job_url,
                url_hash=url_hash,
                source_job_id=str(source_job_id),
                source="remotive",
                posted_date=posted_date,
                score=None,
                status="new",
                duplicate_group_key=duplicate_group_key
            )
            db.add(new_job)
            inserted_count += 1
        except Exception as exc:
            failed_jobs.append(f"remotive job {job.get('id')}: {exc}")
            skipped_count += 1
    run_record.finished_at = datetime.utcnow()
    run_record.status = "success" if not failed_jobs else "partial_success"
    run_record.jobs_inserted = inserted_count
    run_record.jobs_skipped = skipped_count
    run_record.error_message = "\n".join(failed_jobs) if failed_jobs else None
    db.commit()
    db.close()
    return {
        "status": run_record.status,
        "jobs_fetched": len(jobs),
        "jobs_inserted": inserted_count,
        "jobs_skipped": skipped_count,
        "error_message": run_record.error_message
    }

def run_remotive_collector():
    categories = [
        "software-dev",
        "software development",
        "devops / sysadmin"
    ]
    summary = {
        "status": "success",
        "jobs_fetched": 0,
        "jobs_inserted": 0,
        "jobs_skipped": 0,
        "error_message": None
    }
    for category in categories:
        result = save_remotive_jobs(category)
        summary["jobs_fetched"] += result["jobs_fetched"]
        summary["jobs_inserted"] += result["jobs_inserted"]
        summary["jobs_skipped"] += result["jobs_skipped"]
        if result["error_message"]:
            summary["error_message"] = (summary["error_message"] or "") + "\n" + result["error_message"]
        if result["status"] != "success":
            summary["status"] = result["status"]
    print(f"remotive: {summary}")
    return summary
import hashlib
from datetime import datetime
from typing import Any

import requests
from sqlalchemy.orm import Session

from app.db.models import Job
from app.db.session import SessionLocal
from app.services.contact_extractor import extract_contact_email_from_text


def hash_url(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()


def parse_remotive_datetime(value: str | None) -> datetime | None:
    if not value:
        return None

    value = value.strip()
    if not value:
        return None

    try:
        if value.endswith("Z"):
            value = value.replace("Z", "+00:00")
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def normalize_remote_type(location_text: str | None, description_text: str | None) -> str:
    location = (location_text or "").strip().lower()
    description = (description_text or "").strip().lower()

    remote_location_keywords = [
        "remote",
        "work from home",
        "distributed",
        "anywhere",
        "telecommute",
        "home-based",
        "worldwide",
        "global",
    ]

    hybrid_location_keywords = [
        "hybrid",
        "flexible hybrid",
        "partially remote",
    ]

    onsite_location_keywords = [
        "on-site",
        "onsite",
        "in office",
        "in-office",
        "office-based",
    ]

    if any(keyword in location for keyword in hybrid_location_keywords):
        return "hybrid"

    if any(keyword in location for keyword in remote_location_keywords):
        return "remote"

    if any(keyword in location for keyword in onsite_location_keywords):
        return "onsite"

    hybrid_description_keywords = [
        "hybrid",
        "flexible hybrid",
        "partially remote",
        "split between home and office",
        "split time between",
    ]

    remote_description_keywords = [
        "fully remote",
        "this is a remote role",
        "remote role",
        "remote-first",
        "work from home",
        "distributed team",
        "remote position",
        "anywhere in the",
    ]

    onsite_description_keywords = [
        "this is an onsite role",
        "this is an on-site role",
        "in-office role",
        "office-based role",
        "must work from office",
        "required to be in office",
    ]

    if any(keyword in description for keyword in hybrid_description_keywords):
        return "hybrid"

    if any(keyword in description for keyword in remote_description_keywords):
        return "remote"

    if any(keyword in description for keyword in onsite_description_keywords):
        return "onsite"

    if "must be located" in description or "must reside in" in description:
        return "remote" if "remote" in location else "unknown"

    if "relocation" in description:
        return "onsite"

    return "unknown"


def fetch_remotive_jobs(category: str | None = None, limit: int | None = None) -> list[dict[str, Any]]:
    api_url = "https://remotive.com/api/remote-jobs"

    params: dict[str, Any] = {}
    if category:
        params["category"] = category
    if limit is not None:
        params["limit"] = limit

    response = requests.get(api_url, params=params, timeout=30)
    response.raise_for_status()

    data = response.json()
    jobs = data.get("jobs", [])

    if isinstance(jobs, list):
        print(f"remotive: API returned {len(jobs)} job(s) for category={category!r}")
        return jobs

    print(f"remotive: unexpected response shape for category={category!r}")
    return []


def save_remotive_jobs(category: str) -> tuple[int, int]:
    jobs = fetch_remotive_jobs(category=category)
    db: Session = SessionLocal()

    inserted_count = 0
    skipped_count = 0

    try:
        for job in jobs:
            source_job_id = job.get("id")
            company_name = job.get("company_name") or "Unknown Company"
            title = job.get("title") or "Unknown Title"
            job_url = job.get("url")
            posted_date = parse_remotive_datetime(job.get("publication_date"))

            location_name = job.get("candidate_required_location")
            department = job.get("category")
            employment_type = job.get("job_type")
            description = job.get("description")
            contact_email = extract_contact_email_from_text(description)
            remote_type = normalize_remote_type(location_name, description)

            if not source_job_id or not job_url:
                skipped_count += 1
                continue

            url_hash = hash_url(job_url)

            existing_job = db.query(Job).filter(
                Job.source == "remotive",
                Job.source_job_id == str(source_job_id)
            ).first()

            if not existing_job:
                existing_job = db.query(Job).filter(Job.url_hash == url_hash).first()

            if existing_job:
                if not existing_job.source_job_id:
                    existing_job.source_job_id = str(source_job_id)

                if not existing_job.posted_date and posted_date:
                    existing_job.posted_date = posted_date

                if not existing_job.description and description:
                    existing_job.description = description

                if not existing_job.contact_email and contact_email:
                    existing_job.contact_email = contact_email

                if (not existing_job.remote_type or existing_job.remote_type == "unknown") and remote_type:
                    existing_job.remote_type = remote_type

                if not existing_job.department and department:
                    existing_job.department = department

                if not existing_job.employment_type and employment_type:
                    existing_job.employment_type = employment_type

                skipped_count += 1
                continue

            new_job = Job(
                company=company_name,
                title=title,
                location=location_name,
                remote_type=remote_type,
                department=department,
                team=None,
                employment_type=employment_type,
                contact_email=contact_email,
                salary_min=None,
                salary_max=None,
                description=description,
                url=job_url,
                url_hash=url_hash,
                source_job_id=str(source_job_id),
                source="remotive",
                posted_date=posted_date,
                score=None,
                status="new",
            )

            db.add(new_job)
            inserted_count += 1

        db.commit()
        print(
            f"remotive/{category}: processed {len(jobs)} job(s), "
            f"inserted {inserted_count}, skipped {skipped_count}"
        )
        return inserted_count, skipped_count

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
