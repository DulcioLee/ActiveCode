from datetime import datetime, timedelta, timezone
from math import ceil
from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import desc, func, or_
from sqlalchemy.orm import Session

from app.db.models import Job, JobMatch, TailoredResume
from app.db.session import SessionLocal
from app.services.job_section_parser import parse_job_sections
from app.services.resume_generator import generate_tailored_resume

router = APIRouter()

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

ALLOWED_STATUSES = {"new", "saved", "skipped", "applied"}
ALLOWED_PAGE_SIZES = {10, 25, 50, 100}
ALLOWED_CONTACT_FILTERS = {"", "yes", "no"}

DEFAULT_PROFILE_ID = 1


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def parse_optional_int(value: str | None) -> int | None:
    if value is None:
        return None

    value = value.strip()
    if value == "":
        return None

    return int(value)


def build_jobs_page_url(
    page: int,
    page_size: int,
    source: str | None,
    remote_type: str | None,
    status: str | None,
    min_score: int | None,
    has_contact_email: str | None,
) -> str:
    params: dict[str, str | int] = {
        "page": page,
        "page_size": page_size,
    }

    if source:
        params["source"] = source

    if remote_type:
        params["remote_type"] = remote_type

    if status:
        params["status"] = status

    if min_score is not None:
        params["min_score"] = min_score

    if has_contact_email:
        params["has_contact_email"] = has_contact_email

    return f"/jobs/?{urlencode(params)}"


@router.get("/", response_class=HTMLResponse)
def list_jobs(
    request: Request,
    source: str | None = Query(default=None),
    remote_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    min_score: str | None = Query(default=None),
    has_contact_email: str | None = Query(default=""),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    parsed_min_score = parse_optional_int(min_score)

    if page_size not in ALLOWED_PAGE_SIZES:
        page_size = 25

    if has_contact_email not in ALLOWED_CONTACT_FILTERS:
        has_contact_email = ""

    query = db.query(Job)

    if source:
        query = query.filter(Job.source == source)

    if remote_type:
        query = query.filter(Job.remote_type == remote_type)

    if status:
        query = query.filter(Job.status == status)

    if parsed_min_score is not None:
        query = query.filter(Job.score >= parsed_min_score)

    if has_contact_email == "yes":
        query = query.filter(Job.contact_email.isnot(None))
        query = query.filter(Job.contact_email != "")
    elif has_contact_email == "no":
        query = query.filter(or_(Job.contact_email.is_(None), Job.contact_email == ""))

    total_jobs = query.count()
    total_pages = max(1, ceil(total_jobs / page_size)) if total_jobs > 0 else 1

    if page > total_pages:
        page = total_pages

    offset = (page - 1) * page_size

    jobs = (
        query.order_by(desc(Job.score), desc(Job.posted_date), desc(Job.id))
        .offset(offset)
        .limit(page_size)
        .all()
    )

    available_sources = [
        value[0]
        for value in db.query(Job.source).distinct().order_by(Job.source).all()
        if value[0]
    ]

    available_remote_types = [
        value[0]
        for value in db.query(Job.remote_type).distinct().order_by(Job.remote_type).all()
        if value[0]
    ]

    available_statuses = [
        value[0]
        for value in db.query(Job.status).distinct().order_by(Job.status).all()
        if value[0]
    ]

    prev_page_url = None
    next_page_url = None

    if page > 1:
        prev_page_url = build_jobs_page_url(
            page=page - 1,
            page_size=page_size,
            source=source,
            remote_type=remote_type,
            status=status,
            min_score=parsed_min_score,
            has_contact_email=has_contact_email,
        )

    if page < total_pages:
        next_page_url = build_jobs_page_url(
            page=page + 1,
            page_size=page_size,
            source=source,
            remote_type=remote_type,
            status=status,
            min_score=parsed_min_score,
            has_contact_email=has_contact_email,
        )

    current_page_url = build_jobs_page_url(
        page=page,
        page_size=page_size,
        source=source,
        remote_type=remote_type,
        status=status,
        min_score=parsed_min_score,
        has_contact_email=has_contact_email,
    )

    start_item = offset + 1 if total_jobs > 0 else 0
    end_item = min(offset + page_size, total_jobs) if total_jobs > 0 else 0

    total_job_count = db.query(func.count(Job.id)).scalar() or 0
    new_job_count = db.query(func.count(Job.id)).filter(Job.status == "new").scalar() or 0
    saved_job_count = db.query(func.count(Job.id)).filter(Job.status == "saved").scalar() or 0
    applied_job_count = db.query(func.count(Job.id)).filter(Job.status == "applied").scalar() or 0
    skipped_job_count = db.query(func.count(Job.id)).filter(Job.status == "skipped").scalar() or 0
    contact_email_count = (
        db.query(func.count(Job.id))
        .filter(Job.contact_email.isnot(None))
        .filter(Job.contact_email != "")
        .scalar()
        or 0
    )

    average_score_value = db.query(func.avg(Job.score)).filter(Job.score.isnot(None)).scalar()
    average_score = round(float(average_score_value), 1) if average_score_value is not None else None

    dashboard = {
        "total_jobs": total_job_count,
        "new_jobs": new_job_count,
        "saved_jobs": saved_job_count,
        "applied_jobs": applied_job_count,
        "skipped_jobs": skipped_job_count,
        "average_score": average_score,
        "contact_email_jobs": contact_email_count,
    }

    return templates.TemplateResponse(
        request,
        "jobs_list.html",
        {
            "jobs": jobs,
            "filters": {
                "source": source or "",
                "remote_type": remote_type or "",
                "status": status or "",
                "min_score": min_score or "",
                "page_size": page_size,
                "has_contact_email": has_contact_email or "",
            },
            "available_sources": available_sources,
            "available_remote_types": available_remote_types,
            "available_statuses": available_statuses,
            "allowed_statuses": sorted(ALLOWED_STATUSES),
            "dashboard": dashboard,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total_jobs": total_jobs,
                "total_pages": total_pages,
                "start_item": start_item,
                "end_item": end_item,
                "prev_page_url": prev_page_url,
                "next_page_url": next_page_url,
                "current_page_url": current_page_url,
            },
        },
    )


@router.get("/radar", response_class=HTMLResponse)
def radar_view(
    request: Request,
    min_score: int = Query(default=80, ge=0),
    days: int = Query(default=14, ge=1, le=90),
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    jobs = (
        db.query(Job)
        .filter(Job.status == "new")
        .filter(Job.score.isnot(None))
        .filter(Job.score >= min_score)
        .filter(Job.posted_date.isnot(None))
        .filter(Job.posted_date >= cutoff)
        .order_by(desc(Job.score), desc(Job.posted_date), desc(Job.id))
        .limit(limit)
        .all()
    )

    return templates.TemplateResponse(
        request,
        "radar.html",
        {
            "jobs": jobs,
            "min_score": min_score,
            "days": days,
            "limit": limit,
        },
    )


@router.get("/saved", response_class=HTMLResponse)
def saved_jobs_view(
    request: Request,
    db: Session = Depends(get_db),
):
    jobs = (
        db.query(Job)
        .filter(Job.status == "saved")
        .order_by(desc(Job.score), desc(Job.posted_date), desc(Job.id))
        .all()
    )

    return templates.TemplateResponse(
        request,
        "saved_jobs.html",
        {
            "jobs": jobs,
        },
    )


@router.get("/jobs/{job_id}", response_class=HTMLResponse)
def job_detail(
    request: Request,
    job_id: int,
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    matches = (
        db.query(JobMatch)
        .filter(JobMatch.job_id == job.id)
        .order_by(desc(JobMatch.weight), JobMatch.id)
        .all()
    )

    tailored_resumes = (
        db.query(TailoredResume)
        .filter(TailoredResume.job_id == job.id)
        .order_by(desc(TailoredResume.created_at), desc(TailoredResume.id))
        .all()
    )

    parsed_sections = parse_job_sections(job.description)

    return templates.TemplateResponse(
        request,
        "job_detail.html",
        {
            "job": job,
            "matches": matches,
            "tailored_resumes": tailored_resumes,
            "parsed_sections": parsed_sections,
            "allowed_statuses": sorted(ALLOWED_STATUSES),
        },
    )


@router.post("/jobs/{job_id}/status")
def update_job_status(
    job_id: int,
    status: str = Form(...),
    next_url: str = Form("/jobs/"),
    db: Session = Depends(get_db),
):
    if status not in ALLOWED_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status: {status}")

    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    job.status = status
    db.commit()

    return RedirectResponse(url=next_url, status_code=303)


@router.post("/jobs/{job_id}/generate-resume")
def generate_resume_for_job(
    job_id: int,
    next_url: str = Form(default=""),
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    try:
        tailored_resume = generate_tailored_resume(
            db=db,
            profile_id=DEFAULT_PROFILE_ID,
            job_id=job_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return RedirectResponse(
        url=f"/jobs/tailored-resumes/{tailored_resume.id}",
        status_code=303,
    )


@router.get("/tailored-resumes/{resume_id}", response_class=HTMLResponse)
def tailored_resume_detail(
    request: Request,
    resume_id: int,
    db: Session = Depends(get_db),
):
    tailored_resume = (
        db.query(TailoredResume)
        .filter(TailoredResume.id == resume_id)
        .first()
    )

    if not tailored_resume:
        raise HTTPException(status_code=404, detail="Tailored resume not found")

    job = db.query(Job).filter(Job.id == tailored_resume.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Related job not found")

    return templates.TemplateResponse(
        request,
        "tailored_resume_detail.html",
        {
            "tailored_resume": tailored_resume,
            "job": job,
        },
    )
