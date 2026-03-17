from typing import Dict


SECTION_PATTERNS = {
    "about_company": [
        "about vercel",
        "about us",
        "about company",
        "about the company",
    ],
    "about_role": [
        "about the role",
        "about this role",
        "role overview",
    ],
    "responsibilities": [
        "what you will do",
        "responsibilities",
        "what you'll do",
        "in this role you will",
    ],
    "requirements": [
        "about you",
        "requirements",
        "what we're looking for",
        "what we are looking for",
        "you should have",
        "qualifications",
        "minimum qualifications",
    ],
    "bonus": [
        "bonus if you",
        "nice to have",
        "preferred qualifications",
        "bonus points",
    ],
    "benefits": [
        "benefits",
        "what we offer",
        "perks",
        "compensation and benefits",
    ],
}


def normalize_line(line: str) -> str:
    return " ".join(line.strip().lower().split())


def detect_section_name(line: str) -> str | None:
    normalized = normalize_line(line)

    for section_name, patterns in SECTION_PATTERNS.items():
        for pattern in patterns:
            if pattern in normalized:
                return section_name

    return None


def parse_job_sections(text: str | None) -> Dict[str, str]:
    if not text:
        return {
            "general": "",
            "about_company": "",
            "about_role": "",
            "responsibilities": "",
            "requirements": "",
            "bonus": "",
            "benefits": "",
        }

    sections: dict[str, list[str]] = {
        "general": [],
        "about_company": [],
        "about_role": [],
        "responsibilities": [],
        "requirements": [],
        "bonus": [],
        "benefits": [],
    }

    current_section = "general"

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        detected = detect_section_name(line)
        if detected:
            current_section = detected
            continue

        sections[current_section].append(line)

    return {key: "\n".join(value).strip() for key, value in sections.items()}
