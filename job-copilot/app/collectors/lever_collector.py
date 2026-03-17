import hashlib
from datetime import datetime, timezone
from typing import Any

from app.services.text_cleaner import clean_job_description

import requests
from sqlalchemy.orm import Session

from app.db.models import Job, CollectorRun
from app.db.session import SessionLocal
from app.services.contact_extractor import extract_contact_email_from_text

def hash_url(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()

def parse_lever_datetime(value: int | str | None) -> datetime | None:
    if value is None:
        return None
    try:
        if isinstance(value, int):
            return datetime.fromtimestamp(value / 1000, tz=timezone.utc)
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return None
            if value.isdigit():
                return datetime.fromtimestamp(int(value) / 1000, tz=timezone.utc)
            if value.endswith("Z"):
                value = value.replace("Z", "+00:00")
            return datetime.fromisoformat(value)
    except (ValueError, TypeError, OSError):
        return None
    return None

def fetch_lever_jobs(company: str) -> list[dict[str, Any]]:
    api_url = f"https://api.lever.co/v0/postings/{company}?mode=json"
    response = requests.get(api_url, timeout=30)
    if response.status_code == 404:
        print(f"lever/{company}: no public Lever board found")
        return []
    response.raise_for_status()
    data = response.json()
    if isinstance(data, list):
        return data
    return []

def extract_lever_description(job: dict[str, Any]) -> str | None:
    parts: list[str] = []
    description_plain = job.get("descriptionPlain")
    if isinstance(description_plain, str) and description_plain.strip():
        parts.append(description_plain.strip())
    description = job.get("description")
    if isinstance(description, str) and description.strip() and description.strip() not in parts:
        parts.append(description.strip())
    additional = job.get("additional")
    if isinstance(additional, str) and additional.strip():
        parts.append(additional.strip())
    lists = job.get("lists")
    if isinstance(lists, list):
        for section in lists:
            if not isinstance(section, dict):
                continue
            section_text_parts: list[str] = []
            heading = section.get("text")
            if isinstance(heading, str) and heading.strip():
                section_text_parts.append(heading.strip())
            content = section.get("content")
            if isinstance(content, list):
                for item in content:
                    if isinstance(item, str) and item.strip():
                        section_text_parts.append(item.strip())
            if section_text_parts:
                parts.append("\n".join(section_text_parts))
    if parts:
        return clean_job_description("\n\n".join(parts))
    return None

def normalize_remote_type(location_text: str | None, description_text: str | None) -> str:
    location = (location_text or "").strip().lower()
    description = (description_text or "").strip().lower()
    remote_location_keywords = [
        "remote", "work from home", "distributed", "anywhere", "telecommute", "home-based"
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
    combined = description
    hybrid_description_keywords = [
        "hybrid", "flexible hybrid", "partially remote", "split between home and office", "split time between"
    ]
    remote_description_keywords = [
        "fully remote", "this is a remote role", "remote role", "remote-first", "work from home", "distributed team", "remote position", "anywhere in the"
    ]
    onsite_description_keywords = [
        "this is an onsite role", "this is an on-site role", "in-office role", "office-based role", "must work from office", "required to be in office"
    ]
    if any(keyword in combined for keyword in hybrid_description_keywords):
        return "hybrid"
    if any(keyword in combined for keyword in remote_description_keywords):
        return "remote"
    if any(keyword in combined for keyword in onsite_description_keywords):
        return "onsite"
    if "must be located" in combined or "must reside in" in combined:
        return "remote" if "remote" in location else "unknown"
    if "relocation" in combined:
        return "onsite"
    return "unknown"

def save_lever_jobs(company: str):
    jobs = fetch_lever_jobs(company)
    db: Session = SessionLocal()
    inserted_count = 0
    skipped_count = 0
    failed_jobs = []
    run_record = CollectorRun(
        source="lever",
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
            job_url = job.get("hostedUrl")
            job_id = job.get("id")
            posted_date = parse_lever_datetime(job.get("updatedAt"))
            if not job_url or not job_id:
                skipped_count += 1
                continue
            url_hash = hash_url(job_url)
            existing_job = db.query(Job).filter(
                Job.source == "lever",
                Job.company == company,
                Job.source_job_id == str(job_id)
            ).first()
            if not existing_job:
                existing_job = db.query(Job).filter(Job.url_hash == url_hash).first()
            location_name = job.get("location")
            def normalize_field(val):
                return (val or "").strip().lower()
            duplicate_group_key = f"{normalize_field(company)}|{normalize_field(job.get('title'))}|{normalize_field(location_name)}"
            if existing_job:
                existing_job.duplicate_group_key = duplicate_group_key
                db.commit()
                skipped_count += 1
                continue
            description = extract_lever_description(job)
            contact_email = extract_contact_email_from_text(description)
            remote_type = normalize_remote_type(location_name, description)
            department = job.get("department")
            employment_type = job.get("employmentType")
            team = job.get("team")
            new_job = Job(
                company=company,
                title=job.get("title", "Unknown Title"),
                location=location_name,
                remote_type=remote_type,
                department=department,
                team=team,
                employment_type=employment_type,
                contact_email=contact_email,
                salary_min=None,
                salary_max=None,
                description=description,
                url=job_url,
                url_hash=url_hash,
                source_job_id=str(job_id),
                source="lever",
                posted_date=posted_date,
                score=None,
                status="new",
                duplicate_group_key=duplicate_group_key
            )
            db.add(new_job)
            inserted_count += 1
        except Exception as exc:
            failed_jobs.append(f"{company} job {job.get('id')}: {exc}")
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

def run_lever_collector():
    companies = [
        "offchainlabs",
        "Eyeline",
        "bogaardgroup"
    ]
    summary = {
        "status": "success",
        "jobs_fetched": 0,
        "jobs_inserted": 0,
        "jobs_skipped": 0,
        "error_message": None
    }
    for company in companies:
        result = save_lever_jobs(company)
        summary["jobs_fetched"] += result["jobs_fetched"]
        summary["jobs_inserted"] += result["jobs_inserted"]
        summary["jobs_skipped"] += result["jobs_skipped"]
        if result["error_message"]:
            summary["error_message"] = (summary["error_message"] or "") + "\n" + result["error_message"]
        if result["status"] != "success":
            summary["status"] = result["status"]
    print(f"lever: {summary}")
    return summary
import hashlib
from datetime import datetime, timezone
from typing import Any

import requests
from sqlalchemy.orm import Session

from app.db.models import Job
from app.db.session import SessionLocal
from app.services.contact_extractor import extract_contact_email_from_text


def hash_url(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()


def parse_lever_datetime(value: int | str | None) -> datetime | None:
    if value is None:
        return None

    try:
        if isinstance(value, int):
            return datetime.fromtimestamp(value / 1000, tz=timezone.utc)

        if isinstance(value, str):
            value = value.strip()
            if not value:
                return None

            if value.isdigit():
                return datetime.fromtimestamp(int(value) / 1000, tz=timezone.utc)

            if value.endswith("Z"):
                value = value.replace("Z", "+00:00")

            return datetime.fromisoformat(value)

    except (ValueError, TypeError, OSError):
        return None

    return None


def fetch_lever_jobs(company: str) -> list[dict[str, Any]]:
    api_url = f"https://api.lever.co/v0/postings/{company}?mode=json"

    response = requests.get(api_url, timeout=30)

    if response.status_code == 404:
        print(f"lever/{company}: no public Lever board found")
        return []

    response.raise_for_status()

    data = response.json()
    if isinstance(data, list):
        return data

    return []


def extract_lever_description(job: dict[str, Any]) -> str | None:
    parts: list[str] = []

    description_plain = job.get("descriptionPlain")
    if isinstance(description_plain, str) and description_plain.strip():
        parts.append(description_plain.strip())

    description = job.get("description")
    if isinstance(description, str) and description.strip() and description.strip() not in parts:
        parts.append(description.strip())

    additional = job.get("additional")
    if isinstance(additional, str) and additional.strip():
        parts.append(additional.strip())

    lists = job.get("lists")
    if isinstance(lists, list):
        for section in lists:
            if not isinstance(section, dict):
                continue

            section_text_parts: list[str] = []

            heading = section.get("text")
            if isinstance(heading, str) and heading.strip():
                section_text_parts.append(heading.strip())

            content = section.get("content")
            if isinstance(content, list):
                for item in content:
                    if isinstance(item, str) and item.strip():
                        section_text_parts.append(item.strip())

            if section_text_parts:
                parts.append("\n".join(section_text_parts))

    if parts:
        return "\n\n".join(parts)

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

    combined = description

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

    if any(keyword in combined for keyword in hybrid_description_keywords):
        return "hybrid"

    if any(keyword in combined for keyword in remote_description_keywords):
        return "remote"

    if any(keyword in combined for keyword in onsite_description_keywords):
        return "onsite"

    if "must be located" in combined or "must reside in" in combined:
        return "remote" if "remote" in location else "unknown"

    if "relocation" in combined:
        return "onsite"

    return "unknown"


def save_lever_jobs(company: str) -> tuple[int, int]:
    jobs = fetch_lever_jobs(company)
    db: Session = SessionLocal()

    inserted_count = 0
    skipped_count = 0

    try:
        for job in jobs:
            source_job_id = job.get("id")
            title = job.get("text") or "Unknown Title"
            job_url = job.get("hostedUrl") or job.get("applyUrl")
            posted_date = parse_lever_datetime(job.get("createdAt"))

            categories = job.get("categories") or {}
            location_name = None
            department = None
            team = None
            employment_type = None

            if isinstance(categories, dict):
                location_name = categories.get("location")
                department = categories.get("department")
                team = categories.get("team")
                employment_type = categories.get("commitment")

            description = extract_lever_description(job)
            contact_email = extract_contact_email_from_text(description)
            remote_type = normalize_remote_type(location_name, description)

            if not source_job_id or not job_url:
                skipped_count += 1
                continue

            url_hash = hash_url(job_url)

            existing_job = db.query(Job).filter(
                Job.source == "lever",
                Job.company == company,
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

                if not existing_job.team and team:
                    existing_job.team = team

                if not existing_job.employment_type and employment_type:
                    existing_job.employment_type = employment_type

                skipped_count += 1
                continue

            new_job = Job(
                company=company,
                title=title,
                location=location_name,
                remote_type=remote_type,
                department=department,
                team=team,
                employment_type=employment_type,
                contact_email=contact_email,
                salary_min=None,
                salary_max=None,
                description=description,
                url=job_url,
                url_hash=url_hash,
                source_job_id=str(source_job_id),
                source="lever",
                posted_date=posted_date,
                score=None,
                status="new",
            )

            db.add(new_job)
            inserted_count += 1

        db.commit()
        return inserted_count, skipped_count

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
