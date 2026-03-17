import re
from dataclasses import dataclass
from typing import Iterable

from sqlalchemy.orm import Session, joinedload

from app.db.models import (
    CandidateCertification,
    CandidateExperience,
    CandidateProfile,
    CandidateSkill,
    Job,
    TailoredResume,
)
from app.services.job_section_parser import parse_job_sections


@dataclass
class JobFamilyResult:
    family: str
    confidence: int


STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "your", "you",
    "our", "are", "will", "all", "has", "have", "using", "use", "within",
    "their", "about", "role", "team", "job", "work", "works", "working",
    "required", "preferred", "years", "year", "experience", "strong", "ability",
    "include", "including", "across", "build", "building", "develop",
    "development", "support", "engineering", "engineer", "software", "systems",
    "system",
}


JOB_FAMILY_KEYWORDS = {
    "software": [
        "software engineer",
        "backend",
        "full stack",
        "full-stack",
        "developer",
        "application engineer",
        "api",
        "accounts",
        "platform application",
    ],
    "security": [
        "security engineer",
        "cyber",
        "cybersecurity",
        "application security",
        "devsecops",
        "security analyst",
        "security operations",
        "soc",
        "vulnerability",
        "threat",
        "iam",
        "identity",
        "cloud security",
    ],
    "cloud_platform": [
        "platform engineer",
        "cloud engineer",
        "infrastructure",
        "site reliability",
        "sre",
        "devops",
        "cloud security",
        "kubernetes",
        "terraform",
        "aws",
        "azure",
        "gcp",
    ],
}


SOFTWARE_SKILL_BOOSTS = {
    "c#", ".net", "asp.net core", "backend development", "rest apis", "sql",
    "sql server", "t-sql", "stored procedures", "python", "git", "ci/cd",
    "systems integration", "azure devops", "javascript", "vue.js", "nuxt.js",
}

SECURITY_SKILL_BOOSTS = {
    "cybersecurity", "application security", "vulnerability management",
    "security hardening", "security monitoring", "devsecops", "tenable",
    "defender", "wazuh", "splunk", "role-based access control", "sscp",
    "ccsp", "security+", "cysa+", "pentest+",
}

CLOUD_PLATFORM_SKILL_BOOSTS = {
    "aws", "azure", "gcp", "terraform", "docker", "kubernetes", "ci/cd",
    "pipeline automation", "azure devops", "gitlab", "jenkins",
    "systems administration", "linux", "windows server", "iis administration",
    "devsecops",
}

SOFTWARE_CERT_BOOSTS = {"pcap", "project+"}
SECURITY_CERT_BOOSTS = {"security+", "cysa+", "pentest+", "sscp", "ccsp"}
CLOUD_PLATFORM_CERT_BOOSTS = {"ccsp", "security+", "network+"}

HARD_NEGATIVE_TITLE_WORDS = {
    "compliance",
    "audit",
    "auditor",
    "governance",
    "risk",
    "grc",
    "policy",
}

SOFT_NEGATIVE_TITLE_WORDS = {
    "associate",
    "analyst",
}


def tokenize(text: str | None) -> list[str]:
    if not text:
        return []

    words = re.findall(r"[A-Za-z0-9\.\+#/-]+", text.lower())
    return [word for word in words if len(word) > 2 and word not in STOP_WORDS]


def normalize_text(value: str | None) -> str:
    return (value or "").strip().lower()


def text_overlap_score(job_tokens: set[str], text: str | None) -> int:
    if not text:
        return 0

    text_tokens = set(tokenize(text))
    return len(job_tokens.intersection(text_tokens))


def get_job_sections(job: Job) -> dict[str, str]:
    return parse_job_sections(job.description)


def build_job_text(job: Job) -> str:
    sections = get_job_sections(job)

    parts = [
        job.title or "",
        job.company or "",
        job.location or "",
        job.department or "",
        job.team or "",
        job.employment_type or "",
        sections.get("about_role", ""),
        sections.get("responsibilities", ""),
        sections.get("requirements", ""),
        sections.get("bonus", ""),
        sections.get("general", ""),
    ]
    return "\n".join(part for part in parts if part)


def build_job_token_set(job: Job) -> set[str]:
    return set(tokenize(build_job_text(job)))


def detect_job_family(job: Job) -> JobFamilyResult:
    text = build_job_text(job).lower()
    title = normalize_text(job.title)

    family_scores = {
        "software": 0,
        "security": 0,
        "cloud_platform": 0,
    }

    for family, keywords in JOB_FAMILY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text:
                family_scores[family] += 3
            if keyword in title:
                family_scores[family] += 4

    best_family = max(family_scores, key=family_scores.get)
    return JobFamilyResult(family=best_family, confidence=family_scores[best_family])


def get_skill_family_boost(skill_name: str, family: str) -> int:
    normalized = normalize_text(skill_name)

    if family == "software" and normalized in SOFTWARE_SKILL_BOOSTS:
        return 8
    if family == "security" and normalized in SECURITY_SKILL_BOOSTS:
        return 8
    if family == "cloud_platform" and normalized in CLOUD_PLATFORM_SKILL_BOOSTS:
        return 8

    return 0


def get_cert_family_boost(cert_name: str, family: str) -> int:
    normalized = normalize_text(cert_name)

    if family == "software" and normalized in SOFTWARE_CERT_BOOSTS:
        return 6
    if family == "security" and normalized in SECURITY_CERT_BOOSTS:
        return 6
    if family == "cloud_platform" and normalized in CLOUD_PLATFORM_CERT_BOOSTS:
        return 6

    return 0


def get_experience_family_boost(experience: CandidateExperience, family: str) -> int:
    text = f"{experience.title} {experience.company} {experience.description or ''}".lower()

    if family == "software":
        keywords = [".net", "api", "backend", "sql", "application", "developer", "programmer", "c#"]
    elif family == "security":
        keywords = ["security", "cyber", "vulnerability", "monitoring", "hardening", "devsecops"]
    else:
        keywords = ["cloud", "platform", "infrastructure", "devops", "terraform", "docker", "kubernetes"]

    score = 0
    for keyword in keywords:
        if keyword in text:
            score += 3

    return score


def build_weighted_skill_text(job: Job) -> str:
    sections = get_job_sections(job)

    requirements = sections.get("requirements", "")
    responsibilities = sections.get("responsibilities", "")
    bonus = sections.get("bonus", "")
    general = sections.get("general", "")
    about_role = sections.get("about_role", "")

    weighted_parts = [
        requirements,
        requirements,
        responsibilities,
        about_role,
        general,
        bonus,
    ]

    return "\n".join(part for part in weighted_parts if part)


def select_top_skills(job: Job, skills: Iterable[CandidateSkill], family: str, limit: int = 12) -> list[str]:
    weighted_job_tokens = set(tokenize(build_weighted_skill_text(job)))
    scored_skills: list[tuple[int, str]] = []

    for skill in skills:
        skill_text = f"{skill.skill_name} {skill.category or ''} {skill.proficiency_level or ''}"
        score = text_overlap_score(weighted_job_tokens, skill_text)
        score += get_skill_family_boost(skill.skill_name, family)

        if skill.years_experience:
            score += min(skill.years_experience, 10)

        proficiency = normalize_text(skill.proficiency_level)
        if proficiency == "advanced":
            score += 4
        elif proficiency == "intermediate":
            score += 2

        scored_skills.append((score, skill.skill_name))

    scored_skills.sort(key=lambda item: (-item[0], item[1].lower()))

    deduped: list[str] = []
    seen = set()
    for _, skill_name in scored_skills:
        normalized = skill_name.strip().lower()
        if normalized not in seen:
            seen.add(normalized)
            deduped.append(skill_name)

    return deduped[:limit]


def build_weighted_bullet_text(job: Job) -> str:
    sections = get_job_sections(job)

    responsibilities = sections.get("responsibilities", "")
    requirements = sections.get("requirements", "")
    about_role = sections.get("about_role", "")
    general = sections.get("general", "")

    weighted_parts = [
        responsibilities,
        responsibilities,
        requirements,
        about_role,
        general,
    ]

    return "\n".join(part for part in weighted_parts if part)


def select_top_experience_bullets(
    job: Job,
    experiences: Iterable[CandidateExperience],
    family: str,
    limit: int = 8,
) -> list[str]:
    weighted_job_tokens = set(tokenize(build_weighted_bullet_text(job)))
    scored_bullets: list[tuple[int, str]] = []

    for experience in experiences:
        context_score = text_overlap_score(
            weighted_job_tokens,
            f"{experience.title} {experience.company} {experience.description or ''}",
        )
        context_score += get_experience_family_boost(experience, family)

        for bullet in experience.bullets:
            bullet_score = text_overlap_score(weighted_job_tokens, bullet.bullet_text)
            total_score = bullet_score + context_score

            bullet_text_lower = bullet.bullet_text.lower()
            if family == "software":
                if any(word in bullet_text_lower for word in ["c#", ".net", "sql", "api", "backend", "application"]):
                    total_score += 5
            elif family == "security":
                if any(word in bullet_text_lower for word in ["security", "vulnerability", "monitoring", "hardening", "devsecops"]):
                    total_score += 5
            elif family == "cloud_platform":
                if any(word in bullet_text_lower for word in ["cloud", "infrastructure", "pipeline", "automation", "docker", "kubernetes"]):
                    total_score += 5

            scored_bullets.append((total_score, bullet.bullet_text))

    scored_bullets.sort(key=lambda item: (-item[0], item[1].lower()))

    deduped: list[str] = []
    seen = set()
    for _, bullet in scored_bullets:
        normalized = bullet.strip().lower()
        if normalized not in seen:
            seen.add(normalized)
            deduped.append(bullet)

    if not deduped:
        fallback: list[str] = []
        for experience in experiences:
            for bullet in experience.bullets:
                fallback.append(bullet.bullet_text)
        return fallback[:limit]

    return deduped[:limit]


def select_top_certifications(
    certifications: Iterable[CandidateCertification],
    family: str,
    limit: int = 5,
) -> list[str]:
    scored_certs: list[tuple[int, str]] = []

    for cert in certifications:
        score = get_cert_family_boost(cert.certification_name, family)

        issuer = normalize_text(cert.issuer)
        if issuer in {"comptia", "isc2", "python institute"}:
            score += 1

        scored_certs.append((score, cert.certification_name))

    scored_certs.sort(key=lambda item: (-item[0], item[1].lower()))

    deduped: list[str] = []
    seen = set()
    for _, cert_name in scored_certs:
        normalized = cert_name.strip().lower()
        if normalized not in seen:
            seen.add(normalized)
            deduped.append(cert_name)

    return deduped[:limit]


def score_resume_fit(
    job: Job,
    profile: CandidateProfile,
    top_skills: list[str],
    top_bullets: list[str],
    top_certifications: list[str],
    family_result: JobFamilyResult,
) -> tuple[int, str, str]:
    notes: list[str] = []
    score = 0

    job_title = normalize_text(job.title)
    profile_titles = [normalize_text(exp.title) for exp in profile.experiences]
    related_titles = [
        "cloud security engineer",
        "security engineer",
        "devsecops engineer",
        "platform engineer",
        "backend engineer",
        "software engineer",
    ]

    has_hard_negative = any(word in job_title for word in HARD_NEGATIVE_TITLE_WORDS)
    has_soft_negative = [word for word in SOFT_NEGATIVE_TITLE_WORDS if word in job_title]
    has_engineering_anchor = any(
        word in job_title for word in ["engineer", "developer", "architect", "devops", "platform", "backend"]
    )

    title_match = any(job_title in pt or pt in job_title for pt in profile_titles)
    partial_title_match = any(rt in job_title or job_title in rt for rt in related_titles)

    if has_hard_negative:
        score += 0
        notes.append("Title alignment: hard-negative override (0)")
    elif title_match:
        score += 25
        notes.append("Title alignment: strong (+25)")
    elif partial_title_match or any(rt in pt for pt in profile_titles for rt in related_titles):
        score += 15
        notes.append("Title alignment: partial/adjacent (+15)")
    else:
        score += 5
        notes.append("Title alignment: weak (+5)")

    hard_negative_hits = [word for word in HARD_NEGATIVE_TITLE_WORDS if word in job_title]
    for word in hard_negative_hits:
        score -= 20
        notes.append(f"Title penalty: strong negative word(s) found ({word}) (-20)")

    for word in has_soft_negative:
        score -= 10
        notes.append(f"Title penalty: soft negative word(s) found ({word}) (-10)")

    # Section-aware skill matching
    job_sections = get_job_sections(job)
    section_skill_matches = {sec: [] for sec in ["requirements", "responsibilities", "bonus", "about_role", "general"]}
    for skill in top_skills:
        matched_section = None
        for sec in section_skill_matches:
            section_text = job_sections.get(sec, "")
            if skill.lower() in section_text.lower():
                section_skill_matches[sec].append(skill)
                matched_section = sec
                break
        if matched_section:
            notes.append(f"Skill '{skill}' matched in {matched_section.capitalize()} section.")
        else:
            notes.append(f"Skill '{skill}' matched in job, but section unclear.")

    # Section-aware bullet matching
    section_bullet_matches = {sec: [] for sec in ["requirements", "responsibilities", "bonus", "about_role", "general"]}
    for bullet in top_bullets:
        matched_section = None
        for sec in section_bullet_matches:
            section_text = job_sections.get(sec, "")
            if bullet.lower() in section_text.lower():
                section_bullet_matches[sec].append(bullet)
                matched_section = sec
                break
        if matched_section:
            notes.append(f"Experience bullet '{bullet}' aligned with {matched_section.capitalize()} section.")
        else:
            notes.append(f"Experience bullet '{bullet}' aligned with job, but section unclear.")

    # Certification boosts
    cert_boost_notes = []
    for cert in top_certifications:
        boost = get_cert_family_boost(cert, family_result.family)
        if boost > 0:
            cert_boost_notes.append(f"Certification '{cert}' boosted {family_result.family.replace('_', ' ')} fit (+{boost}).")
    if cert_boost_notes:
        notes.extend(cert_boost_notes)

    # Skill scoring
    weighted_skill_tokens = set(tokenize(build_weighted_skill_text(job)))
    direct_skill_matches = sum(1 for skill in top_skills if normalize_text(skill) in weighted_skill_tokens)
    related_skills = [
        "application security", "devsecops", "vulnerability management", "monitoring",
        "cloud", "iam", "rbac", "apis", "backend", "infrastructure"
    ]
    adjacent_skill_matches = sum(
        1 for skill in top_skills if any(rs in normalize_text(skill) for rs in related_skills)
    )
    skill_score = min(direct_skill_matches * 5 + adjacent_skill_matches * 3, 30)
    score += skill_score
    notes.append(
        f"Skill overlap: {direct_skill_matches} direct, {adjacent_skill_matches} adjacent ({skill_score} points)"
    )

    # Bullet scoring
    weighted_bullet_tokens = set(tokenize(build_weighted_bullet_text(job)))
    direct_bullet_matches = sum(
        1 for bullet in top_bullets if any(token in weighted_bullet_tokens for token in tokenize(bullet))
    )
    related_bullet_keywords = [
        "devsecops", "cloud", "security", "vulnerability", "monitoring", "backend", "infrastructure"
    ]
    adjacent_bullet_matches = sum(
        1 for bullet in top_bullets if any(rb in bullet.lower() for rb in related_bullet_keywords)
    )
    bullet_score = min(direct_bullet_matches * 5 + adjacent_bullet_matches * 3, 30)
    score += bullet_score
    notes.append(
        f"Experience bullet overlap: {direct_bullet_matches} direct, {adjacent_bullet_matches} adjacent ({bullet_score} points)"
    )

    # Certification scoring
    direct_cert_matches = sum(1 for cert in top_certifications if normalize_text(cert) in weighted_skill_tokens)
    strong_certs = ["ccsp", "cysa+", "security+", "sscp", "pentest+"]
    strong_cert_matches = sum(
        1 for cert in top_certifications if any(sc in normalize_text(cert) for sc in strong_certs)
    )
    cert_score = min(direct_cert_matches * 5 + strong_cert_matches * 7, 20)
    if has_hard_negative:
        cert_score = min(cert_score, 10)
    score += cert_score
    notes.append(
        f"Certification alignment: {direct_cert_matches} direct, {strong_cert_matches} strong ({cert_score} points)"
    )

    # Family scoring
    detected_family = family_result.family
    job_family_tokens = set(tokenize(job.title))
    family_match = detected_family in job_family_tokens or family_result.confidence >= 7
    family_score = 10 if family_match else 2
    if has_hard_negative:
        family_score = min(family_score, 4)
    score += family_score
    notes.append(f"Job family match: {detected_family} (confidence {family_result.confidence})")

    fit_score = max(0, min(score, 100))

    if fit_score >= 70:
        fit_level = "strong"
    elif fit_score >= 40:
        fit_level = "moderate"
    else:
        fit_level = "weak"

    if has_hard_negative and not has_engineering_anchor and fit_level == "strong":
        fit_level = "moderate"
        notes.append("Fit level cap applied due to hard-negative non-engineering title")

    fit_notes = "\n".join(notes)
    return fit_score, fit_level, fit_notes


def build_focus_areas(top_skills: list[str], top_certifications: list[str], family: str) -> list[str]:
    focus: list[str] = []

    for skill in top_skills[:6]:
        focus.append(skill)

    for cert in top_certifications[:2]:
        if cert not in focus:
            focus.append(cert)

    if family == "security" and "DevSecOps" not in focus:
        focus.append("DevSecOps")
    elif family == "software" and "Backend Development" not in focus:
        focus.append("Backend Development")
    elif family == "cloud_platform" and "Cloud Security" not in focus:
        focus.append("Cloud Security")

    deduped: list[str] = []
    seen = set()
    for item in focus:
        normalized = normalize_text(item)
        if normalized not in seen:
            seen.add(normalized)
            deduped.append(item)

    return deduped[:8]


def build_generated_summary(
    job: Job,
    profile: CandidateProfile,
    top_skills: list[str],
    family: str,
) -> str:
    job_title = job.title or "target role"
    company = job.company or "the company"
    top_skill_text = ", ".join(top_skills[:5]) if top_skills else "secure backend systems, APIs, and engineering delivery"

    if family == "software":
        return (
            f"{profile.full_name} is a backend and application-focused engineer targeting the {job_title} role at {company}. "
            f"Brings 10+ years of IT experience and 6+ years of development-focused engineering work spanning APIs, SQL-driven systems, "
            f"secure application delivery, and internal enterprise platforms. Strongest alignment for this role includes {top_skill_text}."
        )

    if family == "security":
        return (
            f"{profile.full_name} is a security and DevSecOps-focused engineer targeting the {job_title} role at {company}. "
            f"Brings 10+ years of IT experience and 6+ years of engineering work spanning vulnerability management, secure systems, "
            f"application security, monitoring, and enterprise platform support. Strongest alignment for this role includes {top_skill_text}."
        )

    return (
        f"{profile.full_name} is a platform and cloud-oriented engineer targeting the {job_title} role at {company}. "
        f"Brings 10+ years of IT experience and 6+ years of engineering work spanning secure systems, automation, DevOps practices, "
        f"and enterprise infrastructure support. Strongest alignment for this role includes {top_skill_text}."
    )


def build_markdown_resume(
    profile: CandidateProfile,
    job: Job,
    summary: str,
    top_skills: list[str],
    top_bullets: list[str],
    top_certifications: list[str],
    focus_areas: list[str],
) -> str:
    lines: list[str] = []

    lines.append(f"# {profile.full_name}")
    if profile.location:
        lines.append(profile.location)

    contact_parts = []
    if profile.email:
        contact_parts.append(profile.email)
    if profile.phone:
        contact_parts.append(profile.phone)
    if profile.linkedin_url:
        contact_parts.append(profile.linkedin_url)
    if profile.github_url:
        contact_parts.append(profile.github_url)
    if profile.portfolio_url:
        contact_parts.append(profile.portfolio_url)

    if contact_parts:
        lines.append(" | ".join(contact_parts))

    lines.append("")
    lines.append(f"## Tailored For: {job.title} at {job.company}")
    lines.append("")
    lines.append("## Professional Summary")
    lines.append(summary)

    if focus_areas:
        lines.append("")
        lines.append("## Focus Areas")
        lines.append(" | ".join(focus_areas))

    lines.append("")
    lines.append("## Relevant Skills")
    for skill in top_skills:
        lines.append(f"- {skill}")

    lines.append("")
    lines.append("## Relevant Experience Highlights")
    for bullet in top_bullets:
        lines.append(f"- {bullet}")

    if profile.education_items:
        lines.append("")
        lines.append("## Education")
        for item in profile.education_items:
            education_line = f"- {item.school}"
            if item.degree:
                education_line += f", {item.degree}"
            if item.field_of_study:
                education_line += f" in {item.field_of_study}"
            if item.graduation_year:
                education_line += f" ({item.graduation_year})"
            lines.append(education_line)

    if top_certifications:
        lines.append("")
        lines.append("## Certifications")
        for cert_name in top_certifications:
            lines.append(f"- {cert_name}")

    return "\n".join(lines)


def generate_tailored_resume(db: Session, profile_id: int, job_id: int) -> TailoredResume:
    profile = (
        db.query(CandidateProfile)
        .options(
            joinedload(CandidateProfile.skills),
            joinedload(CandidateProfile.experiences).joinedload(CandidateExperience.bullets),
            joinedload(CandidateProfile.education_items),
            joinedload(CandidateProfile.certifications),
        )
        .filter(CandidateProfile.id == profile_id)
        .first()
    )

    if not profile:
        raise ValueError(f"CandidateProfile not found: {profile_id}")

    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise ValueError(f"Job not found: {job_id}")

    family_result = detect_job_family(job)

    top_skills = select_top_skills(job, profile.skills, family_result.family)
    top_bullets = select_top_experience_bullets(job, profile.experiences, family_result.family)
    top_certifications = select_top_certifications(profile.certifications, family_result.family)

    generated_summary = build_generated_summary(job, profile, top_skills, family_result.family)
    focus_areas = build_focus_areas(top_skills, top_certifications, family_result.family)

    generated_skills = "\n".join(f"- {skill}" for skill in top_skills)
    generated_experience_highlights = "\n".join(f"- {bullet}" for bullet in top_bullets)

    full_markdown = build_markdown_resume(
        profile=profile,
        job=job,
        summary=generated_summary,
        top_skills=top_skills,
        top_bullets=top_bullets,
        top_certifications=top_certifications,
        focus_areas=focus_areas,
    )

    fit_score, fit_level, fit_notes = score_resume_fit(
        job=job,
        profile=profile,
        top_skills=top_skills,
        top_bullets=top_bullets,
        top_certifications=top_certifications,
        family_result=family_result,
    )

    tailored_resume = TailoredResume(
        job_id=job.id,
        profile_id=profile.id,
        generated_summary=generated_summary,
        generated_skills=generated_skills,
        generated_experience_highlights=generated_experience_highlights,
        full_markdown=full_markdown,
        fit_score=fit_score,
        fit_level=fit_level,
        fit_notes=fit_notes,
    )

    db.add(tailored_resume)
    db.commit()
    db.refresh(tailored_resume)

    return tailored_resume
