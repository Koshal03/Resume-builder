"""Shared section schema for the editor, analysis and exports."""

import re

from .profiles import destination, link_text, profile_rows

# (name, label, placeholder, widget, character limit)
PERSONAL = [
    ("name", "Full name", "Alex Patel", "text", 100),
    ("title", "Professional title", "Data Analyst", "text", 120),
    ("email", "Email", "alex@example.com", "email", 180),
    ("phone", "Phone", "+91 98765 43210", "tel", 50),
    ("location", "Location", "Jaipur, India", "text", 110),
    ("links", "Portfolio or profile links", "", "profiles", 600),
]
SUMMARY = (
    "summary",
    "Professional summary",
    "Introduce your experience, specialty and one measurable result.",
    "textarea",
    1600,
)
SKILLS = ("skills", "Skills", "Python, SQL, Tableau, Communication", "textarea", 1600)
GROUPS = {
    "experience": (
        "Work experience",
        "position",
        "briefcase-business",
        [
            ("role", "Job title", "Data Analyst Intern", "text", 140),
            ("company", "Company", "Company name", "text", 140),
            ("dates", "Dates", "Jun 2024 – May 2025", "text", 65),
            (
                "description",
                "Highlights · one per line",
                "Built a dashboard that reduced reporting time by 30%.",
                "textarea",
                3000,
            ),
        ],
    ),
    "education": (
        "Education",
        "qualification",
        "graduation-cap",
        [
            ("degree", "Degree or qualification", "B.Tech in Computer Science", "text", 180),
            ("school", "Institution", "University name", "text", 160),
            ("dates", "Dates or graduation year", "2023 – 2027", "text", 65),
            ("details", "Additional details", "Relevant coursework, honors or GPA", "text", 300),
        ],
    ),
    "projects": (
        "Projects",
        "project",
        "folder-kanban",
        [
            ("title", "Project name", "Sales dashboard", "text", 150),
            ("link", "Project link", "github.com/you/project", "text", 220),
            (
                "description",
                "Highlights · one per line",
                "Describe what you built, how it works and the outcome.",
                "textarea",
                2200,
            ),
        ],
    ),
    "certifications": (
        "Certifications",
        "certification",
        "award",
        [
            ("name", "Certificate", "Data Analytics Certificate", "text", 180),
            ("issuer", "Issuer", "Issuing organization", "text", 140),
            ("dates", "Date", "May 2025", "text", 65),
        ],
    ),
}

LIMIT = 10

SAMPLE = {
    "template": "Modern",
    "name": "Maya Chen",
    "title": "Data Analyst",
    "email": "maya.chen@example.com",
    "phone": "+1 (415) 555-0142",
    "location": "San Francisco, CA",
    "links": "linkedin.com/in/maya-chen-example",
    "summary": "Data analyst with 3 years of experience turning customer and sales data into clear decisions for retail teams. I use SQL and Python to investigate changes in demand and build dashboards that help store managers plan inventory.",
    "skills": "SQL, Python, Excel, Tableau, Power BI, Pandas, NumPy, Statistics, Data visualization, Git, Communication, Problem solving, Teamwork",
    "experience": [
        {
            "role": "Data Analyst",
            "company": "Northwind Retail",
            "dates": "Jan 2024 – Present",
            "description": "Built an automated weekly reporting pipeline in Python and SQL that reduced manual reporting time by 35%.\nDesigned Tableau dashboards to track repeat purchases, inventory levels and seasonal demand across stores.\nPartnered with operations managers to investigate unusual changes in fulfillment time.",
        },
        {
            "role": "Junior Data Analyst",
            "company": "Fieldstone Labs",
            "dates": "Jan 2023 – Dec 2023",
            "description": "Analyzed product returns and shared findings with the customer support team.\nPrepared weekly sales reports and documented common data quality issues for new analysts.",
        },
    ],
    "education": [
        {
            "degree": "B.S. in Computer Science",
            "school": "University of California, Davis",
            "dates": "2022",
            "details": "",
        }
    ],
    "projects": [
        {
            "title": "Customer retention dashboard",
            "link": "",
            "description": "Created a Power BI dashboard to compare purchasing patterns between returning customers and new customers.",
        }
    ],
    "certifications": [],
}


# accent, heading style, alignment, base font size, section gap, suggested first sections
STYLES = {
    "Classic": ("#242536", "serif", "center", 10, 10, []),
    "Modern": ("#5141ba", "line", "left", 10, 10, []),
    "Minimal": ("#303848", "plain", "left", 10, 14, []),
    "Corporate": ("#173f62", "band", "left", 10, 9, ["summary", "experience", "education"]),
    "Fresher": (
        "#117166",
        "line",
        "center",
        10,
        11,
        ["summary", "education", "skills", "projects", "internships"],
    ),
    "Technical": ("#2a5169", "mono", "left", 9.5, 8, ["skills", "experience", "projects"]),
    "Executive": ("#79572a", "serif", "left", 11, 13, ["summary", "achievements", "experience"]),
    "Student": (
        "#3159a8",
        "plain",
        "center",
        10.5,
        12,
        ["education", "projects", "internships", "skills"],
    ),
    "Software Developer": (
        "#274496",
        "mono",
        "left",
        10,
        11,
        ["summary", "skills", "projects", "experience"],
    ),
    "Data Analyst": (
        "#126961",
        "band",
        "left",
        10,
        10,
        ["summary", "skills", "experience", "projects"],
    ),
    "Data Scientist": (
        "#623f85",
        "line",
        "left",
        10.5,
        12,
        ["summary", "skills", "projects", "publications"],
    ),
    "Creative": ("#ac4063", "band", "center", 10.5, 13, ["summary", "projects", "experience"]),
}
SCHEMA = {
    "personal": ("Personal information", "contact", "user-round", PERSONAL),
    "summary": ("Professional summary", "paragraph", "align-left", [SUMMARY]),
    "experience": GROUPS["experience"],
    "education": GROUPS["education"],
    "skills": ("Skills", "skill group", "shapes", [SKILLS]),
    "projects": GROUPS["projects"],
    "internships": ("Internships", "internship", "briefcase-business", GROUPS["experience"][3]),
    "certifications": GROUPS["certifications"],
}
for kind, label, singular, icon in [
    ("achievements", "Achievements", "achievement", "trophy"),
    ("languages", "Languages", "language", "languages"),
    ("volunteer", "Volunteer experience", "role", "heart-handshake"),
    ("publications", "Publications", "publication", "book-open"),
    ("awards", "Awards", "award", "award"),
    ("custom", "Custom section", "entry", "blocks"),
]:
    fields = [("title", "Language" if kind == "languages" else "Title", label, "text", 200)]
    if kind == "languages":
        fields.append(("level", "Proficiency", "Professional working proficiency", "text", 100))
    else:
        fields.extend(
            [
                ("details", "Organization, date or link", "Optional details", "text", 300),
                ("description", "Description", "One highlight per line", "textarea", 1800),
            ]
        )
    SCHEMA[kind] = (label, singular, icon, fields)

CORE = ["personal", "summary", "experience", "education", "skills", "projects"]


def new_resume(template, name="", email="", example=False):
    data = SAMPLE if example else {"name": name, "email": email}
    order = list(dict.fromkeys(["personal", *STYLES[template][-1], *CORE]))
    sections = []
    for key in order:
        if key in ("personal", "summary", "skills"):
            rows = [{field[0]: data.get(field[0], "") for field in SCHEMA[key][3]}]
        else:
            rows = data.get(key, []) or [{}]
        sections.append({"kind": key, "label": SCHEMA[key][0], "rows": rows})
    return validate({"template": template, "sections": sections})


def clean(value, limit):
    if isinstance(value, str):
        value = value.replace("\r\n", "\n")
    if (
        not isinstance(value, str)
        or len(value) > limit
        or re.search(r"[\x00-\x08\x0b-\x1f\x7f]", value)
    ):
        raise ValueError(f"Enter valid text up to {limit} characters per field.")
    return value


def validate(payload):
    """Normalize draft structure without rejecting an unfinished resume."""
    if (
        not isinstance(payload, dict)
        or not isinstance(payload.get("template"), str)
        or payload["template"] not in STYLES
    ):
        raise ValueError("Select a valid template.")
    sections = payload.get("sections")
    if not isinstance(sections, list) or len(sections) > 22 + len(CORE):
        raise ValueError("Use up to 22 sections.")
    result, seen = [], set()
    for section in sections:
        if not isinstance(section, dict) or not isinstance(section.get("kind"), str):
            raise ValueError("Invalid section.")
        kind = section["kind"]
        if kind not in SCHEMA or (kind in seen and kind != "custom"):
            raise ValueError("Unknown or duplicate section.")
        seen.add(kind)
        label, _, _, fields = SCHEMA[kind]
        label = clean(section.get("label", label), 80)
        rows = section.get("rows")
        if not isinstance(rows, list) or len(rows) > (1 if kind == "personal" else LIMIT):
            raise ValueError("Too many entries in this section.")
        values = []
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("Invalid entry.")
            values.append(
                {
                    key: profile_rows(row.get(key, ""))
                    if key == "links"
                    else clean(row.get(key, ""), limit)
                    for key, _, _, _, limit in fields
                }
            )
        if kind in CORE and not values:
            values = [{}]
        if kind == "personal" and not values[0].get("links"):
            values[0]["links"] = [dict(platform="LinkedIn", label="", url="")]
        result.append(
            dict(kind=kind, label=SCHEMA[kind][0] if kind in CORE else label, rows=values)
        )
    # Restore missing core panels in older drafts without erasing optional sections.
    for kind in CORE:
        if kind not in seen:
            row = (
                {"links": [dict(platform="LinkedIn", label="", url="")]}
                if kind == "personal"
                else {}
            )
            result.insert(
                0 if kind == "personal" else len(result),
                dict(kind=kind, label=SCHEMA[kind][0], rows=[row]),
            )
    if len(str(result)) > 56000:
        raise ValueError("This resume is too long. Shorten it before saving.")
    return {"template": payload["template"], "sections": result}


def rows_of(content, kind):
    return [r for s in content["sections"] if s["kind"] == kind for r in s["rows"]]


def personal(content):
    return next(iter(rows_of(content, "personal")), {})


SECTION_KEYS = {
    "summary": "summary",
    "experience": "role",
    "education": "degree",
    "skills": "skills",
    "projects": "title",
}


def missing_fields(content):
    """One source of truth for the editor checklist, progress and both download formats."""
    p = personal(content)
    problems = []
    for key, label, *_ in PERSONAL:
        value = p.get(key, "")
        if key == "links":
            urls = [r["url"].strip() for r in profile_rows(value) if r["url"].strip()]
            if not urls or not all(destination(url) for url in urls):
                problems.append(
                    (key, "Add a valid profile link" if not urls else "Check profile URLs")
                )
        elif not value.strip():
            problems.append((key, label))
        elif key == "email" and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value.strip()):
            problems.append((key, "Check email"))
        elif key == "phone" and not (
            7 <= len(re.sub(r"\D", "", value)) <= 15 and re.fullmatch(r"[\d+()\s.\-]+", value)
        ):
            problems.append((key, "Check phone number"))
    for kind, field in SECTION_KEYS.items():
        entered = [row for row in rows_of(content, kind) if any(v.strip() for v in row.values())]
        if not entered or not all(row.get(field, "").strip() for row in entered):
            problems.append((kind, SCHEMA[kind][0]))
    return problems


def completion(content):
    total = len(PERSONAL) + len(SECTION_KEYS)
    return round(100 * (total - len(missing_fields(content))) / total)


def blocks(data):
    """Ordered style/text pairs, with empty entries omitted across all outputs."""
    items = []
    for s in data["sections"]:
        rows = [
            r for r in s["rows"] if s["kind"] == "personal" or any(v.strip() for v in r.values())
        ]
        if not rows:
            continue
        if s["kind"] != "personal":
            items.append(("heading", s["label"].strip() or SCHEMA[s["kind"]][0]))
        for row in rows:
            r = {k: v.strip() for k, v in row.items() if k != "links" and v.strip()}
            if s["kind"] == "personal":
                items.extend(
                    [
                        ("name", r.get("name")),
                        ("title", r.get("title")),
                        (
                            "contact",
                            "  |  ".join(r[k] for k in ("email", "phone", "location") if k in r),
                        ),
                    ]
                )
                items.extend(
                    ("profile", link_text(link))
                    for link in profile_rows(row.get("links", ""))
                    if link["url"].strip()
                )
            elif s["kind"] in ("skills", "summary"):
                items.append(("body", next(iter(r.values()))))
            else:
                items.append(
                    (
                        "entry",
                        "  |  ".join(
                            v for k, v in r.items() if k not in ("description", "details", "link")
                        ),
                    )
                )
                items.extend([("body", r.get("details")), ("body", r.get("link"))])
                for line in r.get("description", "").splitlines():
                    line = line.lstrip(" \t•*-")
                    if line:
                        items.append(("bullet", "•  " + line))
    return [(k, v) for k, v in items if v]


def as_text(content):
    return "\n".join(v for _, v in blocks(content))
