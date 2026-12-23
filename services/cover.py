"""Evidence-based drafts. All text remains editable."""

import re

from .builder import as_text, personal, rows_of
from .matching import find_skills

LETTER_STYLES = ("Modern", "Classic", "Corporate", "Creative")


def generate(content, role, company, manager):
    info = personal(content)
    skills, soft = find_skills(as_text(content))
    strengths = (skills + soft)[:4]
    listing = (
        (", ".join(strengths[:-1]) + " and " + strengths[-1])
        if len(strengths) > 1
        else "".join(strengths)
    )
    evidence = ""
    for section in ("experience", "internships", "projects", "volunteer", "achievements"):
        for item in rows_of(content, section):
            text = item.get("description", "").strip().lstrip("-• ")
            if text:
                evidence = text.splitlines()[0].rstrip(".") + "."
                if re.match(
                    r"^(Built|Developed|Launched|Worked|Created|Managed|Designed|Coordinated|Led|Helped|Implemented|Improved|Streamlined|Collaborated|Tested|Optimized|Automated|Analyzed|Supported|Wrote|Delivered|Trained|Conducted|Reduced|Increased|Used|Organized|Planned|Prepared|Deployed|Maintained)\b",
                    evidence,
                    re.IGNORECASE,
                ):
                    company_name = item.get("company", "").strip()
                    start = f"At {company_name}, I " if company_name else "I "
                    evidence = start + evidence[0].lower() + evidence[1:]
                break
        if evidence:
            break
    body = [
        f"Dear {manager or 'Hiring Manager'},",
        f"I am applying for the {role} position at {company}. "
        + (
            f"My background in {listing} aligns with this role."
            if strengths
            else "I would welcome the opportunity to contribute to your team."
        ),
    ]
    if evidence:
        body.append(evidence)
    elif rows_of(content, "summary"):
        body.append(rows_of(content, "summary")[0].get("summary", ""))
    body.extend(
        [
            f"I would appreciate the chance to discuss your priorities for the {role} position and how I could help {company} meet them. Thank you for considering my application.",
            "Sincerely,\n" + info.get("name", ""),
        ]
    )
    return info, "\n\n".join(p for p in body if p)


def letter_blocks(contact, body):
    items = [
        ("name", contact.get("name")),
        (
            "contact",
            "  |  ".join(contact[k] for k in ("email", "phone", "location") if contact.get(k)),
        ),
    ]
    items.extend(("paragraph", p.strip()) for p in body.replace("\r\n", "\n").split("\n\n"))
    return [(k, v) for k, v in items if v]
