import re
from collections import Counter
from typing import Iterable

from sqlalchemy.orm import Session

from app.db.models import Job, JobMatch, ProfilePreference


TITLE_BOOST_KEYWORDS = {
    "software engineer": 35,
    "backend engineer": 35,
    "backend developer": 35,
    "platform engineer": 32,
    "devsecops engineer": 35,
    "security engineer": 35,
    "cloud security engineer": 32,
    "application security engineer": 32,
    ".net developer": 30,
    "python developer": 28,
    "developer": 18,
    "engineer": 15,
    "backend": 18,
    "platform": 16,
    "devsecops": 24,
    "security": 16,
    "cloud": 10,
    "api": 10,
}

TITLE_PENALTY_KEYWORDS = {
    "compliance": -40,
    "associate": -20,
    "audit": -35,
    "auditor": -35,
    "risk": -25,
    "governance": -30,
    "analyst": -12,
    "recruiter": -50,
    "sales": -50,
    "account executive": -50,
    "customer success": -45,
    "support specialist": -25,
    "help desk": -20,
    "attorney": -60,
    "counsel": -60,
    "marketing": -45,
    "finance": -35,
}

MUST_HAVE_SKILL_BOOST = 12
NICE_TO_HAVE_SKILL_BOOST = 5
REMOTE_MATCH_BOOST = 12
HYBRID_MATCH_BOOST = 6
ONSITE_PENALTY = -10
UNKNOWN_REMOTE_PENALTY = -3
STALE_JOB_PENALTY = -10
VERY_STALE_JOB_PENALTY = -20


def normalize_text(value: str | None) -> str:
    return (value or "").strip().lower()


def split_csv_text(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip().lower() for item in value.split(",") if item.strip()]


def tokenize(text: str | None) -> list[str]:
    if not text:
        return []
    return re.findall(r"[a-zA-Z0-9\.\+#/-]+", text.lower())


def build_job_text(job: Job) -> str:
    parts = [
        job.title or "",
        job.company or "",
        job.location or "",
        job.department or "",
        job.team or "",
        job.employment_type or "",
        job.description or "",
    ]
    return "\n".join(parts)


def keyword_score(text: str, keyword_weights: dict[str, int]) -> tuple[int, list[tuple[str, int]]]:
    total = 0
    matches: list[tuple[str, int]] = []

    for keyword, weight in keyword_weights.items():
        if keyword in text:
            total += weight
            matches.append((keyword, weight))

    return total, matches


def get_profile_preferences(db: Session) -> ProfilePreference | None:
    return db.query(ProfilePreference).order_by(ProfilePreference.id.desc()).first()


def clear_existing_matches(db: Session, job_id: int) -> None:
    db.query(JobMatch).filter(JobMatch.job_id == job_id).delete()


def add_match(
    db: Session,
    job_id: int,
    criterion: str,
    weight: int,
    matched_value: str | None = None,
    notes: str | None = None,
) -> None:
    db.add(
        JobMatch(
            job_id=job_id,
            criterion=criterion,
            weight=weight,
            matched_value=matched_value,
            notes=notes,
        )
    )


def score_title(job: Job, preferred_titles: list[str], db: Session) -> int:
    score = 0
    title_text = normalize_text(job.title)

    if not title_text:
        return 0

    # Preferred title exact/near matches
    for preferred_title in preferred_titles:
        if preferred_title and preferred_title in title_text:
            score += 25
            add_match(
                db=db,
                job_id=job.id,
                criterion="preferred_title",
                weight=25,
                matched_value=preferred_title,
                notes="Matched preferred title from profile preferences.",
            )

    # Positive title weighting
    boost_score, boost_matches = keyword_score(title_text, TITLE_BOOST_KEYWORDS)
    score += boost_score
    for keyword, weight in boost_matches:
        add_match(
            db=db,
            job_id=job.id,
            criterion="title_boost",
            weight=weight,
            matched_value=keyword,
            notes="Boosted for target job-family title keyword.",
        )

    # Negative title weighting
    penalty_score, penalty_matches = keyword_score(title_text, TITLE_PENALTY_KEYWORDS)
    score += penalty_score
    for keyword, weight in penalty_matches:
        add_match(
            db=db,
            job_id=job.id,
            criterion="title_penalty",
            weight=weight,
            matched_value=keyword,
            notes="Penalized for off-lane or low-priority title keyword.",
        )

    return score


def score_skills(job: Job, must_have_skills: list[str], nice_to_have_skills: list[str], db: Session) -> int:
    score = 0
    job_text = normalize_text(build_job_text(job))

    for skill in must_have_skills:
        if skill and skill in job_text:
            score += MUST_HAVE_SKILL_BOOST
            add_match(
                db=db,
                job_id=job.id,
                criterion="must_have_skill",
                weight=MUST_HAVE_SKILL_BOOST,
                matched_value=skill,
                notes="Matched must-have skill from profile preferences.",
            )

    for skill in nice_to_have_skills:
        if skill and skill in job_text:
            score += NICE_TO_HAVE_SKILL_BOOST
            add_match(
                db=db,
                job_id=job.id,
                criterion="nice_to_have_skill",
                weight=NICE_TO_HAVE_SKILL_BOOST,
                matched_value=skill,
                notes="Matched nice-to-have skill from profile preferences.",
            )

    return score


def score_location_and_remote(job: Job, target_locations: list[str], remote_preferences: list[str], db: Session) -> int:
    score = 0
    location_text = normalize_text(job.location)
    remote_type = normalize_text(job.remote_type)

    for location in target_locations:
        if location and location in location_text:
            score += 8
            add_match(
                db=db,
                job_id=job.id,
                criterion="target_location",
                weight=8,
                matched_value=location,
                notes="Matched preferred target location.",
            )

    if "remote" in remote_preferences:
        if remote_type == "remote":
            score += REMOTE_MATCH_BOOST
            add_match(
                db=db,
                job_id=job.id,
                criterion="remote_preference",
                weight=REMOTE_MATCH_BOOST,
                matched_value="remote",
                notes="Matched preferred remote work style.",
            )
        elif remote_type == "hybrid":
            score += HYBRID_MATCH_BOOST
            add_match(
                db=db,
                job_id=job.id,
                criterion="remote_partial_match",
                weight=HYBRID_MATCH_BOOST,
                matched_value="hybrid",
                notes="Hybrid role partially matches remote preference.",
            )
        elif remote_type == "onsite":
            score += ONSITE_PENALTY
            add_match(
                db=db,
                job_id=job.id,
                criterion="remote_penalty",
                weight=ONSITE_PENALTY,
                matched_value="onsite",
                notes="Onsite role conflicts with remote preference.",
            )
        else:
            score += UNKNOWN_REMOTE_PENALTY
            add_match(
                db=db,
                job_id=job.id,
                criterion="remote_unknown_penalty",
                weight=UNKNOWN_REMOTE_PENALTY,
                matched_value=remote_type or "unknown",
                notes="Unknown remote type slightly penalized.",
            )

    return score


def score_salary(job: Job, target_salary_min: int | None, db: Session) -> int:
    if target_salary_min is None:
        return 0

    score = 0
    salary_max = job.salary_max
    salary_min = job.salary_min

    if salary_max is not None and salary_max >= target_salary_min:
        score += 12
        add_match(
            db=db,
            job_id=job.id,
            criterion="salary_match",
            weight=12,
            matched_value=str(salary_max),
            notes="Salary max meets or exceeds target minimum.",
        )
    elif salary_min is not None and salary_min >= target_salary_min:
        score += 10
        add_match(
            db=db,
            job_id=job.id,
            criterion="salary_match",
            weight=10,
            matched_value=str(salary_min),
            notes="Salary min meets or exceeds target minimum.",
        )
    elif salary_max is not None and salary_max < target_salary_min:
        score -= 15
        add_match(
            db=db,
            job_id=job.id,
            criterion="salary_penalty",
            weight=-15,
            matched_value=str(salary_max),
            notes="Salary max is below target minimum.",
        )

    return score


def score_freshness(job: Job, db: Session) -> int:
    if not job.posted_date:
        return 0

    age_days = (job.discovered_date - job.posted_date).days if job.discovered_date and job.posted_date else None
    if age_days is None:
        return 0

    if age_days <= 7:
        add_match(
            db=db,
            job_id=job.id,
            criterion="freshness",
            weight=10,
            matched_value=f"{age_days} days",
            notes="Very recent posting.",
        )
        return 10

    if age_days <= 14:
        add_match(
            db=db,
            job_id=job.id,
            criterion="freshness",
            weight=5,
            matched_value=f"{age_days} days",
            notes="Recent posting.",
        )
        return 5

    if age_days > 30:
        add_match(
            db=db,
            job_id=job.id,
            criterion="stale_penalty",
            weight=STALE_JOB_PENALTY,
            matched_value=f"{age_days} days",
            notes="Older posting.",
        )
        return STALE_JOB_PENALTY

    if age_days > 60:
        add_match(
            db=db,
            job_id=job.id,
            criterion="very_stale_penalty",
            weight=VERY_STALE_JOB_PENALTY,
            matched_value=f"{age_days} days",
            notes="Very old posting.",
        )
        return VERY_STALE_JOB_PENALTY

    return 0


def score_one_job(job: Job, preferences: ProfilePreference | None, db: Session) -> int:
    clear_existing_matches(db, job.id)

    if not preferences:
        job.score = 0
        return 0

    preferred_titles = split_csv_text(preferences.preferred_titles)
    target_locations = split_csv_text(preferences.target_locations)
    remote_preferences = split_csv_text(preferences.remote_preferences)
    must_have_skills = split_csv_text(preferences.must_have_skills)
    nice_to_have_skills = split_csv_text(preferences.nice_to_have_skills)

    total_score = 0
    total_score += score_title(job, preferred_titles, db)
    total_score += score_skills(job, must_have_skills, nice_to_have_skills, db)
    total_score += score_location_and_remote(job, target_locations, remote_preferences, db)
    total_score += score_salary(job, preferences.target_salary_min, db)
    total_score += score_freshness(job, db)

    job.score = total_score
    return total_score


def score_all_jobs(db: Session) -> tuple[int, int]:
    preferences = get_profile_preferences(db)
    jobs = db.query(Job).all()

    scored_count = 0
    skipped_count = 0

    for job in jobs:
        try:
            score_one_job(job, preferences, db)
            scored_count += 1
        except Exception as exc:
            skipped_count += 1
            print(f"Failed scoring job {job.id} ({job.title}): {exc}")

    db.commit()
    return scored_count, skipped_count
