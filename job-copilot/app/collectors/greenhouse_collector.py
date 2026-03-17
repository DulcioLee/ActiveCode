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

def parse_greenhouse_datetime(value: str | None) -> datetime | None:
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

def fetch_greenhouse_jobs(company: str) -> list[dict[str, Any]]:
    api_url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs"
    response = requests.get(api_url, timeout=30)
    response.raise_for_status()
    data = response.json()
    return data.get("jobs", [])

def fetch_greenhouse_job_detail(company: str, job_id: int) -> dict[str, Any]:
    api_url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs/{job_id}"
    response = requests.get(api_url, timeout=30)
    response.raise_for_status()
    return response.json()

def extract_description(job_detail: dict[str, Any]) -> str | None:
    content = job_detail.get("content")
    if isinstance(content, str) and content.strip():
        return clean_job_description(content)

    metadata = job_detail.get("metadata")
    if isinstance(metadata, list):
        parts: list[str] = []
        for item in metadata:
            if isinstance(item, dict):
                name = item.get("name")
                value = item.get("value")
                if name and value:
                    parts.append(f"{name}: {value}")
        if parts:
            return clean_job_description("\n".join(parts))

    return None

def extract_department(job: dict[str, Any], job_detail: dict[str, Any] | None = None) -> str | None:
    departments = job.get("departments")
    if isinstance(departments, list) and departments:
        first = departments[0]
        if isinstance(first, dict):
            name = first.get("name")
            if isinstance(name, str) and name.strip():
                return name.strip()
    if job_detail:
        departments = job_detail.get("departments")
        if isinstance(departments, list) and departments:
            first = departments[0]
            if isinstance(first, dict):
                name = first.get("name")
                if isinstance(name, str) and name.strip():
                    return name.strip()
    return None

def extract_team(job_detail: dict[str, Any]) -> str | None:
    metadata = job_detail.get("metadata")
    if isinstance(metadata, list):
        for item in metadata:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip().lower()
            value = item.get("value")
            if name in {"team", "org", "organization", "group"} and isinstance(value, str) and value.strip():
                return value.strip()
    return None

def extract_employment_type(job: dict[str, Any], job_detail: dict[str, Any] | None = None) -> str | None:
    for source in [job, job_detail or {}]:
        metadata = source.get("metadata")
        if isinstance(metadata, list):
            for item in metadata:
                if not isinstance(item, dict):
                    continue
                name = str(item.get("name", "")).strip().lower()
                value = item.get("value")
                if name in {"employment type", "commitment", "type"} and isinstance(value, str) and value.strip():
                    return value.strip()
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

def save_greenhouse_jobs(company: str):
    jobs = fetch_greenhouse_jobs(company)
    db: Session = SessionLocal()
    inserted_count = 0
    skipped_count = 0
    failed_jobs = []
    run_record = CollectorRun(
        source="greenhouse",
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
            job_url = job.get("absolute_url")
            job_id = job.get("id")
            posted_date = parse_greenhouse_datetime(job.get("updated_at"))
            if not job_url or not job_id:
                skipped_count += 1
                continue
            url_hash = hash_url(job_url)
            existing_job = db.query(Job).filter(
                Job.source == "greenhouse",
                Job.company == company,
                Job.source_job_id == str(job_id)
            ).first()
            if not existing_job:
                existing_job = db.query(Job).filter(Job.url_hash == url_hash).first()
            location_name = None
            if isinstance(job.get("location"), dict):
                location_name = job["location"].get("name")
            def normalize_field(val):
                return (val or "").strip().lower()
            duplicate_group_key = f"{normalize_field(company)}|{normalize_field(job.get('title'))}|{normalize_field(location_name)}"
            if existing_job:
                existing_job.duplicate_group_key = duplicate_group_key
                db.commit()
                skipped_count += 1
                continue
            description = None
            department = extract_department(job)
            team = None
            employment_type = None
            try:
                job_detail = fetch_greenhouse_job_detail(company, job_id)
                description = extract_description(job_detail)
                department = department or extract_department(job, job_detail)
                team = extract_team(job_detail)
                employment_type = extract_employment_type(job, job_detail)
            except Exception as detail_exc:
                failed_jobs.append(f"{company} job {job_id}: {detail_exc}")
            contact_email = extract_contact_email_from_text(description)
            remote_type = normalize_remote_type(location_name, description)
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
                source="greenhouse",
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

def run_greenhouse_collector():
    companies = [
        "stripe",
        "coinbase",
        "vercel",
        "discord"
    ]
    summary = {
        "status": "success",
        "jobs_fetched": 0,
        "jobs_inserted": 0,
        "jobs_skipped": 0,
        "error_message": None
    }
    for company in companies:
        result = save_greenhouse_jobs(company)
        summary["jobs_fetched"] += result["jobs_fetched"]
        summary["jobs_inserted"] += result["jobs_inserted"]
        summary["jobs_skipped"] += result["jobs_skipped"]
        if result["error_message"]:
            summary["error_message"] = (summary["error_message"] or "") + "\n" + result["error_message"]
        if result["status"] != "success":
            summary["status"] = result["status"]
    print(f"greenhouse: {summary}")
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


def parse_greenhouse_datetime(value: str | None) -> datetime | None:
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


def fetch_greenhouse_jobs(company: str) -> list[dict[str, Any]]:
    api_url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs"

    response = requests.get(api_url, timeout=30)
    response.raise_for_status()

    data = response.json()
    return data.get("jobs", [])


def fetch_greenhouse_job_detail(company: str, job_id: int) -> dict[str, Any]:
    api_url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs/{job_id}"

    response = requests.get(api_url, timeout=30)
    response.raise_for_status()

    return response.json()


def extract_description(job_detail: dict[str, Any]) -> str | None:
    content = job_detail.get("content")
    if isinstance(content, str) and content.strip():
        return content.strip()

    metadata = job_detail.get("metadata")
    if isinstance(metadata, list):
        parts: list[str] = []
        for item in metadata:
            if isinstance(item, dict):
                name = item.get("name")
                value = item.get("value")
                if name and value:
                    parts.append(f"{name}: {value}")
        if parts:
            return "\n".join(parts)

    return None


def extract_department(job: dict[str, Any], job_detail: dict[str, Any] | None = None) -> str | None:
    departments = job.get("departments")
    if isinstance(departments, list) and departments:
        first = departments[0]
        if isinstance(first, dict):
            name = first.get("name")
            if isinstance(name, str) and name.strip():
                return name.strip()

    if job_detail:
        departments = job_detail.get("departments")
        if isinstance(departments, list) and departments:
            first = departments[0]
            if isinstance(first, dict):
                name = first.get("name")
                if isinstance(name, str) and name.strip():
                    return name.strip()

    return None


def extract_team(job_detail: dict[str, Any]) -> str | None:
    metadata = job_detail.get("metadata")
    if isinstance(metadata, list):
        for item in metadata:
            if not isinstance(item, dict):
                continue

            name = str(item.get("name", "")).strip().lower()
            value = item.get("value")

            if name in {"team", "org", "organization", "group"} and isinstance(value, str) and value.strip():
                return value.strip()

    return None


def extract_employment_type(job: dict[str, Any], job_detail: dict[str, Any] | None = None) -> str | None:
    for source in [job, job_detail or {}]:
        metadata = source.get("metadata")
        if isinstance(metadata, list):
            for item in metadata:
                if not isinstance(item, dict):
                    continue

                name = str(item.get("name", "")).strip().lower()
                value = item.get("value")

                if name in {"employment type", "commitment", "type"} and isinstance(value, str) and value.strip():
                    return value.strip()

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


def save_greenhouse_jobs(company: str) -> tuple[int, int]:
    jobs = fetch_greenhouse_jobs(company)
    db: Session = SessionLocal()

    inserted_count = 0
    skipped_count = 0

    try:
        for job in jobs:
            job_url = job.get("absolute_url")
            job_id = job.get("id")
            posted_date = parse_greenhouse_datetime(job.get("updated_at"))

            if not job_url or not job_id:
                skipped_count += 1
                continue

            url_hash = hash_url(job_url)

            existing_job = db.query(Job).filter(
                Job.source == "greenhouse",
                Job.company == company,
                Job.source_job_id == str(job_id)
            ).first()

            if not existing_job:
                existing_job = db.query(Job).filter(Job.url_hash == url_hash).first()

            location_name = None
            if isinstance(job.get("location"), dict):
                location_name = job["location"].get("name")

            if existing_job:
                if not existing_job.source_job_id:
                    existing_job.source_job_id = str(job_id)

                if not existing_job.posted_date and posted_date:
                    existing_job.posted_date = posted_date

                needs_detail = (
                    not existing_job.description
                    or not existing_job.contact_email
                    or not existing_job.remote_type
                    or existing_job.remote_type == "unknown"
                    or not existing_job.department
                    or not existing_job.team
                    or not existing_job.employment_type
                )

                if needs_detail:
                    try:
                        job_detail = fetch_greenhouse_job_detail(company, job_id)
                        description = extract_description(job_detail)
                        contact_email = extract_contact_email_from_text(description)

                        if not existing_job.description and description:
                            existing_job.description = description

                        if not existing_job.contact_email and contact_email:
                            existing_job.contact_email = contact_email

                        normalized_remote_type = normalize_remote_type(
                            location_name,
                            description or existing_job.description
                        )

                        if not existing_job.remote_type or existing_job.remote_type == "unknown":
                            existing_job.remote_type = normalized_remote_type

                        if not existing_job.department:
                            department = extract_department(job, job_detail)
                            if department:
                                existing_job.department = department

                        if not existing_job.team:
                            team = extract_team(job_detail)
                            if team:
                                existing_job.team = team

                        if not existing_job.employment_type:
                            employment_type = extract_employment_type(job, job_detail)
                            if employment_type:
                                existing_job.employment_type = employment_type

                    except Exception as detail_exc:
                        print(f"{company}: failed to update details for existing job {job_id} - {detail_exc}")

                skipped_count += 1
                continue

            description = None
            department = extract_department(job)
            team = None
            employment_type = None

            try:
                job_detail = fetch_greenhouse_job_detail(company, job_id)
                description = extract_description(job_detail)
                department = department or extract_department(job, job_detail)
                team = extract_team(job_detail)
                employment_type = extract_employment_type(job, job_detail)
            except Exception as detail_exc:
                print(f"{company}: failed to fetch details for job {job_id} - {detail_exc}")

            contact_email = extract_contact_email_from_text(description)
            remote_type = normalize_remote_type(location_name, description)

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
                source="greenhouse",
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
