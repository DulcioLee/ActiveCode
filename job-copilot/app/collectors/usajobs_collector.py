import hashlib
import os
from datetime import datetime
from typing import Any

from app.services.text_cleaner import clean_job_description

import requests
from dotenv import load_dotenv
from sqlalchemy.orm import Session

from app.db.models import Job, CollectorRun
from app.db.session import SessionLocal
from app.services.contact_extractor import extract_contact_email_from_text

load_dotenv()

MAX_COMPANY_LENGTH = 255
MAX_TITLE_LENGTH = 255
MAX_LOCATION_LENGTH = 255
MAX_REMOTE_TYPE_LENGTH = 100
MAX_DEPARTMENT_LENGTH = 255
MAX_TEAM_LENGTH = 255
MAX_EMPLOYMENT_TYPE_LENGTH = 100
MAX_SOURCE_JOB_ID_LENGTH = 100
MAX_CONTACT_EMAIL_LENGTH = 255

def safe_truncate(value: str | None, max_length: int) -> str | None:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    if len(value) <= max_length:
        return value
    return value[:max_length]

def hash_url(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()

def parse_usajobs_datetime(value: str | None) -> datetime | None:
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
        "remote", "telework", "virtual", "work from home", "anywhere"
    ]
    hybrid_location_keywords = [
        "hybrid", "partially remote"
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
    if "telework eligible" in description:
        return "hybrid"
    if "telework" in description or "remote" in description or "virtual" in description:
        return "remote"
    if "on-site" in description or "onsite" in description:
        return "onsite"
    return "unknown"

def fetch_usajobs_jobs(
    keyword: str | None = None,
    location_name: str | None = None,
    results_per_page: int = 25,
    page: int = 1,
    remote_indicator: bool | None = None,
) -> list[dict[str, Any]]:
    api_key = os.getenv("USAJOBS_API_KEY")
    user_agent = os.getenv("USAJOBS_USER_AGENT")
    if not api_key:
        raise ValueError("USAJOBS_API_KEY is not set in .env")
    if not user_agent:
        raise ValueError("USAJOBS_USER_AGENT is not set in .env")
    headers = {
        "Host": "data.usajobs.gov",
        "User-Agent": user_agent,
        "Authorization-Key": api_key,
    }
    params: dict[str, Any] = {
        "ResultsPerPage": results_per_page,
        "Page": page,
        "Fields": "Full",
    }
    if keyword:
        params["Keyword"] = keyword
    if location_name:
        params["LocationName"] = location_name
    if remote_indicator is not None:
        params["RemoteIndicator"] = "True" if remote_indicator else "False"
    response = requests.get(
        "https://data.usajobs.gov/api/search",
        headers=headers,
        params=params,
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    items = data.get("SearchResult", {}).get("SearchResultItems", [])
    if isinstance(items, list):
        print(
            f"usajobs: API returned {len(items)} job(s) for "
            f"keyword={keyword!r}, location_name={location_name!r}, "
            f"remote_indicator={remote_indicator!r}, page={page}"
        )
        return items
    return []

def extract_description(descriptor: dict[str, Any]) -> str | None:
    parts: list[str] = []
    qualification_summary = descriptor.get("QualificationSummary")
    if isinstance(qualification_summary, str) and qualification_summary.strip():
        parts.append(qualification_summary.strip())
    user_area = descriptor.get("UserArea", {})
    details = user_area.get("Details", {}) if isinstance(user_area, dict) else {}
    detail_fields = [
        "JobSummary", "MajorDuties", "Requirements", "Evaluations", "HowToApply", "WhatToExpectNext", "RequiredDocuments", "Benefits", "OtherInformation"
    ]
    for field_name in detail_fields:
        value = details.get(field_name)
        if isinstance(value, str) and value.strip():
            parts.append(f"{field_name}: {value.strip()}")
    if parts:
        return clean_job_description("\n\n".join(parts))
    return None

def save_usajobs_jobs(keyword: str, results_per_page: int, remote_indicator: bool):
    jobs = fetch_usajobs_jobs(keyword=keyword, results_per_page=results_per_page, remote_indicator=remote_indicator)
    db: Session = SessionLocal()
    inserted_count = 0
    skipped_count = 0
    failed_jobs = []
    run_record = CollectorRun(
        source="usajobs",
        started_at=datetime.utcnow(),
        status="running",
        jobs_fetched=len(jobs),
        jobs_inserted=0,
        jobs_skipped=0,
        error_message=None
    )
    db.add(run_record)
    db.commit()
    for item in jobs:
        try:
            descriptor = item.get("MatchedObjectDescriptor", {})
            source_job_id = descriptor.get("PositionID")
            company_name = safe_truncate(descriptor.get("OrganizationName"), MAX_COMPANY_LENGTH) or "Unknown Company"
            title = safe_truncate(descriptor.get("PositionTitle"), MAX_TITLE_LENGTH) or "Unknown Title"
            job_url = descriptor.get("PositionURI")
            posted_date = parse_usajobs_datetime(descriptor.get("PublicationDate"))
            location_name = safe_truncate(descriptor.get("PositionLocationDisplay"), MAX_LOCATION_LENGTH)
            department = safe_truncate(descriptor.get("DepartmentName"), MAX_DEPARTMENT_LENGTH)
            employment_type = safe_truncate(descriptor.get("PositionSchedule"), MAX_EMPLOYMENT_TYPE_LENGTH)
            description = extract_description(descriptor)
            contact_email = extract_contact_email_from_text(description)
            remote_type = normalize_remote_type(location_name, description)
            if not source_job_id or not job_url:
                skipped_count += 1
                continue
            url_hash = hash_url(job_url)
            existing_job = db.query(Job).filter(
                Job.source == "usajobs",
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
                source="usajobs",
                posted_date=posted_date,
                score=None,
                status="new",
                duplicate_group_key=duplicate_group_key
            )
            db.add(new_job)
            inserted_count += 1
        except Exception as exc:
            failed_jobs.append(f"usajobs job {item.get('MatchedObjectId')}: {exc}")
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

def run_usajobs_collector():
    queries = [
        {"keyword": "software engineer", "results_per_page": 25, "remote_indicator": True},
        {"keyword": "developer", "results_per_page": 25, "remote_indicator": True},
        {"keyword": "information technology", "results_per_page": 25, "remote_indicator": True}
    ]
    summary = {
        "status": "success",
        "jobs_fetched": 0,
        "jobs_inserted": 0,
        "jobs_skipped": 0,
        "error_message": None
    }
    for q in queries:
        result = save_usajobs_jobs(q["keyword"], q["results_per_page"], q["remote_indicator"])
        summary["jobs_fetched"] += result["jobs_fetched"]
        summary["jobs_inserted"] += result["jobs_inserted"]
        summary["jobs_skipped"] += result["jobs_skipped"]
        if result["error_message"]:
            summary["error_message"] = (summary["error_message"] or "") + "\n" + result["error_message"]
        if result["status"] != "success":
            summary["status"] = result["status"]
    print(f"usajobs: {summary}")
    return summary
import hashlib
import os
from datetime import datetime
from typing import Any

import requests
from dotenv import load_dotenv
from sqlalchemy.orm import Session

from app.db.models import Job
from app.db.session import SessionLocal
from app.services.contact_extractor import extract_contact_email_from_text

load_dotenv()

MAX_COMPANY_LENGTH = 255
MAX_TITLE_LENGTH = 255
MAX_LOCATION_LENGTH = 255
MAX_REMOTE_TYPE_LENGTH = 100
MAX_DEPARTMENT_LENGTH = 255
MAX_TEAM_LENGTH = 255
MAX_EMPLOYMENT_TYPE_LENGTH = 100
MAX_SOURCE_JOB_ID_LENGTH = 100
MAX_CONTACT_EMAIL_LENGTH = 255


def safe_truncate(value: str | None, max_length: int) -> str | None:
    if value is None:
        return None

    value = value.strip()
    if not value:
        return None

    if len(value) <= max_length:
        return value

    return value[:max_length]


def hash_url(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()


def parse_usajobs_datetime(value: str | None) -> datetime | None:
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
        "telework",
        "virtual",
        "work from home",
        "anywhere",
    ]

    hybrid_location_keywords = [
        "hybrid",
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

    if "telework eligible" in description:
        return "hybrid"

    if "telework" in description or "remote" in description or "virtual" in description:
        return "remote"

    if "on-site" in description or "onsite" in description:
        return "onsite"

    return "unknown"


def fetch_usajobs_jobs(
    keyword: str | None = None,
    location_name: str | None = None,
    results_per_page: int = 25,
    page: int = 1,
    remote_indicator: bool | None = None,
) -> list[dict[str, Any]]:
    api_key = os.getenv("USAJOBS_API_KEY")
    user_agent = os.getenv("USAJOBS_USER_AGENT")

    if not api_key:
        raise ValueError("USAJOBS_API_KEY is not set in .env")

    if not user_agent:
        raise ValueError("USAJOBS_USER_AGENT is not set in .env")

    headers = {
        "Host": "data.usajobs.gov",
        "User-Agent": user_agent,
        "Authorization-Key": api_key,
    }

    params: dict[str, Any] = {
        "ResultsPerPage": results_per_page,
        "Page": page,
        "Fields": "Full",
    }

    if keyword:
        params["Keyword"] = keyword

    if location_name:
        params["LocationName"] = location_name

    if remote_indicator is not None:
        params["RemoteIndicator"] = "True" if remote_indicator else "False"

    response = requests.get(
        "https://data.usajobs.gov/api/search",
        headers=headers,
        params=params,
        timeout=30,
    )
    response.raise_for_status()

    data = response.json()
    items = data.get("SearchResult", {}).get("SearchResultItems", [])

    if isinstance(items, list):
        print(
            f"usajobs: API returned {len(items)} job(s) for "
            f"keyword={keyword!r}, location_name={location_name!r}, "
            f"remote_indicator={remote_indicator!r}, page={page}"
        )
        return items

    return []


def extract_description(descriptor: dict[str, Any]) -> str | None:
    parts: list[str] = []

    qualification_summary = descriptor.get("QualificationSummary")
    if isinstance(qualification_summary, str) and qualification_summary.strip():
        parts.append(qualification_summary.strip())

    user_area = descriptor.get("UserArea", {})
    details = user_area.get("Details", {}) if isinstance(user_area, dict) else {}

    detail_fields = [
        "JobSummary",
        "MajorDuties",
        "Requirements",
        "Evaluations",
        "HowToApply",
        "WhatToExpectNext",
        "RequiredDocuments",
        "Benefits",
        "OtherInformation",
    ]

    for field_name in detail_fields:
        value = details.get(field_name)
        if isinstance(value, str) and value.strip():
            parts.append(f"{field_name}: {value.strip()}")

    if parts:
        return "\n\n".join(parts)

    return None


def extract_team(descriptor: dict[str, Any]) -> str | None:
    sub_agency = descriptor.get("SubAgencyName")
    if isinstance(sub_agency, str) and sub_agency.strip():
        return safe_truncate(sub_agency, MAX_TEAM_LENGTH)

    user_area = descriptor.get("UserArea", {})
    details = user_area.get("Details", {}) if isinstance(user_area, dict) else {}
    organization_codes = details.get("OrganizationCodes")

    if isinstance(organization_codes, str) and organization_codes.strip():
        return safe_truncate(organization_codes, MAX_TEAM_LENGTH)

    return None


def extract_employment_type(descriptor: dict[str, Any]) -> str | None:
    offering_types = descriptor.get("PositionOfferingType")
    if isinstance(offering_types, list) and offering_types:
        first = offering_types[0]
        if isinstance(first, dict):
            name = first.get("Name")
            if isinstance(name, str) and name.strip():
                return safe_truncate(name, MAX_EMPLOYMENT_TYPE_LENGTH)

    schedules = descriptor.get("PositionSchedule")
    if isinstance(schedules, list) and schedules:
        first = schedules[0]
        if isinstance(first, dict):
            name = first.get("Name")
            if isinstance(name, str) and name.strip():
                return safe_truncate(name, MAX_EMPLOYMENT_TYPE_LENGTH)

    return None


def extract_contact_email(descriptor: dict[str, Any], description: str | None) -> str | None:
    user_area = descriptor.get("UserArea", {})
    details = user_area.get("Details", {}) if isinstance(user_area, dict) else {}

    how_to_apply = details.get("HowToApply")
    contact_email = extract_contact_email_from_text(how_to_apply)
    if contact_email:
        return safe_truncate(contact_email, MAX_CONTACT_EMAIL_LENGTH)

    contact_email = extract_contact_email_from_text(description)
    if contact_email:
        return safe_truncate(contact_email, MAX_CONTACT_EMAIL_LENGTH)

    return None


def extract_salary(descriptor: dict[str, Any]) -> tuple[int | None, int | None]:
    remuneration = descriptor.get("PositionRemuneration")
    if not isinstance(remuneration, list) or not remuneration:
        return None, None

    first = remuneration[0]
    if not isinstance(first, dict):
        return None, None

    min_value = first.get("MinimumRange")
    max_value = first.get("MaximumRange")

    try:
        salary_min = int(float(min_value)) if min_value is not None else None
    except (ValueError, TypeError):
        salary_min = None

    try:
        salary_max = int(float(max_value)) if max_value is not None else None
    except (ValueError, TypeError):
        salary_max = None

    return salary_min, salary_max


def save_usajobs_jobs(search_config: dict[str, Any]) -> tuple[int, int]:
    keyword = search_config.get("keyword")
    location_name = search_config.get("location_name")
    results_per_page = int(search_config.get("results_per_page", 25))
    remote_indicator = search_config.get("remote_indicator")

    jobs = fetch_usajobs_jobs(
        keyword=keyword,
        location_name=location_name,
        results_per_page=results_per_page,
        page=1,
        remote_indicator=remote_indicator,
    )

    db: Session = SessionLocal()

    inserted_count = 0
    skipped_count = 0

    try:
        for item in jobs:
            descriptor = item.get("MatchedObjectDescriptor", {})
            if not isinstance(descriptor, dict):
                skipped_count += 1
                continue

            source_job_id = safe_truncate(
                str(descriptor.get("PositionID") or item.get("MatchedObjectId") or ""),
                MAX_SOURCE_JOB_ID_LENGTH,
            )

            title = safe_truncate(
                descriptor.get("PositionTitle") or "Unknown Title",
                MAX_TITLE_LENGTH,
            )

            job_url = descriptor.get("PositionURI")

            company_name = safe_truncate(
                descriptor.get("OrganizationName") or "USAJOBS",
                MAX_COMPANY_LENGTH,
            )

            department = safe_truncate(
                descriptor.get("DepartmentName"),
                MAX_DEPARTMENT_LENGTH,
            )

            location_name_value = safe_truncate(
                descriptor.get("PositionLocationDisplay"),
                MAX_LOCATION_LENGTH,
            )

            posted_date = parse_usajobs_datetime(descriptor.get("PublicationStartDate"))
            employment_type = extract_employment_type(descriptor)
            team = extract_team(descriptor)
            description = extract_description(descriptor)
            contact_email = extract_contact_email(descriptor, description)

            remote_type = safe_truncate(
                normalize_remote_type(location_name_value, description),
                MAX_REMOTE_TYPE_LENGTH,
            )

            salary_min, salary_max = extract_salary(descriptor)

            if not source_job_id or not job_url:
                skipped_count += 1
                continue

            url_hash = hash_url(job_url)

            existing_job = db.query(Job).filter(
                Job.source == "usajobs",
                Job.source_job_id == str(source_job_id)
            ).first()

            if not existing_job:
                existing_job = db.query(Job).filter(Job.url_hash == url_hash).first()

            if existing_job:
                if not existing_job.source_job_id:
                    existing_job.source_job_id = source_job_id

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

                if existing_job.salary_min is None and salary_min is not None:
                    existing_job.salary_min = salary_min

                if existing_job.salary_max is None and salary_max is not None:
                    existing_job.salary_max = salary_max

                skipped_count += 1
                continue

            new_job = Job(
                company=company_name,
                title=title,
                location=location_name_value,
                remote_type=remote_type,
                department=department,
                team=team,
                employment_type=employment_type,
                contact_email=contact_email,
                salary_min=salary_min,
                salary_max=salary_max,
                description=description,
                url=job_url,
                url_hash=url_hash,
                source_job_id=source_job_id,
                source="usajobs",
                posted_date=posted_date,
                score=None,
                status="new",
            )

            db.add(new_job)
            inserted_count += 1

        db.commit()
        print(
            f"usajobs/{keyword or 'no-keyword'}: processed {len(jobs)} job(s), "
            f"inserted {inserted_count}, skipped {skipped_count}"
        )
        return inserted_count, skipped_count

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
