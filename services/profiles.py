"""Profile rows, legacy link conversion and HTTP(S) destinations."""

import re
from urllib.parse import urlsplit

PLATFORMS = {
    "LinkedIn": "linkedin.com/in/your-name",
    "GitHub": "github.com/your-name",
    "Instagram": "instagram.com/your-name",
    "Portfolio": "yourname.dev",
    "Kaggle": "kaggle.com/your-name",
    "LeetCode": "leetcode.com/u/your-name",
    "GitLab": "gitlab.com/your-name",
    "Behance": "behance.net/your-name",
    "Dribbble": "dribbble.com/your-name",
    "Medium": "medium.com/@your-name",
    "YouTube": "youtube.com/@your-name",
    "X": "x.com/your-name",
    "Custom": "example.org/profile",
}
MAX_LINKS = 15


def destination(value):
    """Return a link target or an empty string while the user is still typing."""
    value = value.strip()
    if not value or re.search(r"""[\s<>"'\\\x00-\x1f]""", value):
        return ""
    url = value if "://" in value else "https://" + value
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").encode("idna").decode("ascii")
        if parts.scheme not in ("http", "https") or parts.username is not None or parts.port == 0:
            return ""
    except (ValueError, UnicodeError):
        return ""
    if not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", host, re.I):
        return ""
    return url


def profile_rows(value):
    """Accept the old free-text field as well as the structured list saved by the editor."""
    if isinstance(value, str):
        rows = []
        for url in re.split(
            r"[\n|]+|[,;]\s*(?=(?:https?://|www\.|[\w.-]+\.\w+))|\s+(?=https?://)", value.strip()
        ):
            url = url.strip()
            if not url:
                continue
            platform = next(
                (
                    name
                    for name, example in PLATFORMS.items()
                    if re.match(
                        r"^(?:https?://)?(?:www\.)?" + re.escape(example.split("/")[0]) + r"(/|$)",
                        url,
                        re.I,
                    )
                ),
                "Portfolio",
            )
            rows.append({"platform": platform, "label": "", "url": url})
        return rows
    if not isinstance(value, list) or len(value) > MAX_LINKS:
        raise ValueError(f"Use up to {MAX_LINKS} profile links.")
    rows = []
    for row in value:
        if not isinstance(row, dict):
            raise ValueError("Invalid profile row.")
        platform, label, url = row.get("platform"), row.get("label", ""), row.get("url", "")
        if (
            not all(isinstance(s, str) for s in (platform, label, url))
            or platform not in PLATFORMS
            or len(url) > 600
            or len(label) > 45
            or re.search(r"[\x00-\x1f\x7f]", label + url)
        ):
            raise ValueError("Check the platform, label and web address.")
        rows.append(dict(platform=platform, label=label, url=url))
    return rows


def link_text(row):
    label = row["platform"]
    if label == "Custom":
        label = row["label"].strip() or "Website"
    return label + "  |  " + row["url"].strip()
