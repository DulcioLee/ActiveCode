import html
import re
from bs4 import BeautifulSoup


def clean_job_description(raw_text: str | None) -> str | None:
    if not raw_text:
        return None

    # First decode HTML entities like &lt;div&gt;
    decoded = html.unescape(raw_text)

    # Then strip HTML tags
    soup = BeautifulSoup(decoded, "html.parser")
    text = soup.get_text(separator="\n")

    # Normalize whitespace
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    cleaned = "\n".join(lines)

    # Collapse excessive blank lines
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()

    return cleaned or None
