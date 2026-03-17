import re

EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)


def extract_contact_email_from_text(text: str | None) -> str | None:
    if not text:
        return None

    match = EMAIL_PATTERN.search(text)
    if not match:
        return None

    return match.group(0)
