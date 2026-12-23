"""English-language section detection, candidate facts and a 100-point rubric."""

import re
from datetime import date

from .matching import find_skills, rank_roles

HEADINGS = {
    "Summary": "summary|professional summary|career summary|objective|career objective|about me|profile|professional profile|personal statement|overview|executive summary",
    "Experience": "experience|work experience|work history|professional experience|employment history|employment|work|internship|internships|internship experience|relevant experience|professional background|career history",
    "Education": "education|academic background|academic qualification|academic qualifications|education and training|qualifications|academics|educational qualification|educational qualifications|educational background",
    "Skills": "skills|technical skills|skill set|soft skills|technologies|tools|core skills|key skills|skills and tools|core competencies|technical expertise|languages and tools|technical proficiencies|technical competencies",
    "Projects": "project|projects|key projects|academic projects|personal projects|selected projects|project experience|portfolio projects",
    "Certifications": "certification|certifications|licenses and certifications|certificate|certificates|courses|certifications and courses|training and certifications",
    "Other": "languages|hobbies|interests|references|awards|achievements|volunteering|volunteer experience|publications|contact|contact information|personal details|activities",
}
NAMES = {alias: label for label, variants in HEADINGS.items() for alias in variants.split("|")}
EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]{1,100}@[\w.-]{1,255}\.[a-zA-Z]{2,24}")
PHONE = re.compile(r"(?<![\w])(?:\+?\d{1,3}[ .-]?)?(?:\(?\d{2,5}\)?[ .-]?){1,3}\d{3,5}(?!\w)")
URL = re.compile(
    r"(?<![@\w])(?:https?://|www\.|(?:linkedin\.com|github\.com|gitlab\.com|behance\.net)/|(?:[\w-]{1,63}\.){1,6}(?:com|net|org|dev|io|in|me|co)\b)[^\s|,;<>]*",
    re.IGNORECASE,
)
DEGREE = re.compile(
    r"\b(?:bachelor|master|ph\.?d|doctorate|university|college|institute|b\.?\s?tech|m\.?\s?tech|b\.?s\.?c?\b|m\.?s\.?c?\b|b\.?a\b|b\.?e\b|mba|bca|mca|diploma|high school|b\.?com|bba)\b",
    re.IGNORECASE,
)
MONTH = r"jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec"
DATE = rf"(?:(?:{MONTH})[a-z]*\.?\s+|(?:0?[1-9]|1[012])[/.-])?(?:19|20)\d{{2}}"
RANGE = re.compile(
    rf"\b({DATE})\s*(?:-|–|—|to)\s*({DATE}|present|current|now|ongoing|today)\b", re.IGNORECASE
)
VERBS = re.compile(
    r"\b(?:achieved|analyzed|analysed|automated|built|coordinated|created|cut|decreased|delivered|deployed|designed|developed|directed|drove|engineered|grew|implemented|improved|increased|launched|led|managed|mentored|migrated|optimized|optimised|organized|owned|produced|reduced|resolved|saved|scaled|shipped|simplified|spearheaded|streamlined|trained|wrote|tested|maintained|integrated)\b",
    re.IGNORECASE,
)
METRIC = re.compile(
    r"(?:[$€£₹]\s*\d[\d,.]*|\b\d[\d,.]*\+?\s*(?:%|x\b|[km]\b|percent\b|(?:customers?|requests?|clients?|projects?|dashboards?|people|teams?|students?|records?|users?|hours?|minutes?|seconds?|days?|transactions?|reports?|employees?|downloads?|sales|accounts?|sites?|stores?|endpoints?|ms|rows?|orders?)\b))",
    re.IGNORECASE,
)


def split_sections(lines):
    sections = {"Header": []}
    current = "Header"
    for line in lines:
        line = line.strip()
        prefix, _, rest = line.partition(":")
        key = prefix.strip(" •:-–—|").casefold().replace("&", "and")
        if key in NAMES:
            current = NAMES[key]
            sections.setdefault(current, [])
            line = rest.strip()
        if line:
            sections[current].append(line)
    return {key: "\n".join(lines) for key, lines in sections.items()}


def identity(lines):
    name, title = "", ""
    for i, line in enumerate(lines[:10]):
        if EMAIL.search(line) and not re.search(r"[|•]", line):
            continue
        first = re.split(r"\s+[–—-]\s+|[|•,]", line)[0]
        first = re.sub(r"^(?:full\s+)?name\s*:\s*", "", first, flags=re.IGNORECASE).strip()
        if first.lower() in NAMES or not re.fullmatch(r"[^\W\d_][^\d_@:/|,]{1,60}", first):
            continue
        if re.search(
            r"\b(resume|curriculum|vitae|cv|engineer|designer|developer|analyst|student|manager|phone|email|mobile|address|experience|contact|linkedin|portfolio|objective|profile|data science|intern|summary|skills|education)\b",
            first,
            re.IGNORECASE,
        ):
            continue
        if not 1 <= len(first.split()) <= 5 or not all(c.isalpha() or c in " .-'’" for c in first):
            continue
        name = first
        tail = line.partition("|")[2].strip() or (lines[i + 1] if i + 1 < len(lines) else "")
        if (
            re.search(
                r"\b(?:analyst|engineer|designer|developer|student|scientist|lead|manager|specialist|consultant|intern|architect|writer|coordinator|programmer|associate|administrator|graduate|researcher|accountant|executive)\b",
                tail,
                re.IGNORECASE,
            )
            and len(tail) <= 85
            and not EMAIL.search(tail)
        ):
            title = re.split(r"\s*[|•]\s*", tail)[0]
        break
    return name, title


def contacts(text):
    email_match = EMAIL.search(text)
    phone = ""
    for line in text.splitlines():
        for match in PHONE.finditer(RANGE.sub(" ", line)):
            possible = match.group()
            if 9 <= len(re.sub(r"\D", "", possible)) <= 15 and not re.search(
                r"\b(?:19|20)\d{2}[-– ](?:19|20)\d{2}\b", possible
            ):
                phone = possible
                break
        if phone:
            break
    links = list(dict.fromkeys(m.group().rstrip(".)]") for m in URL.finditer(EMAIL.sub(" ", text))))
    by_url = {}
    for link in links:
        by_url.setdefault(re.sub(r"^https?://", "", link, flags=re.I).rstrip("/"), link)
    return email_match.group() if email_match else "", phone, list(by_url.values())[:15]


def month_index(token, now):
    year = re.search(r"(?:19|20)\d{2}", token)
    if not year:
        return now
    month = token.lower()[:3]
    if month in MONTH.split("|"):
        offset = MONTH.split("|").index(month)
    elif re.match(r"\d{1,2}[/.-]", token):
        offset = int(re.match(r"\d+", token).group()) - 1
    else:
        offset = 0
    return int(year.group()) * 12 + offset


def experience(text, sections):
    intro = sections["Header"] + "\n" + sections.get("Summary", "")
    explicit = re.search(
        r"\b(\d{1,2}(?:\.\d)?)\+?\s*(?:years?|yrs?)\b(?:\s+of)?(?:\s+\w+){0,3}\s+experience\b",
        intro,
        re.IGNORECASE,
    )
    if explicit and float(explicit.group(1)) <= 65:
        years, source = float(explicit.group(1)), "Stated in the introduction"
    else:
        today = date.today()
        now = today.year * 12 + today.month - 1
        months = set()
        for start, end in RANGE.findall(sections.get("Experience", "")):
            a, b = month_index(start, now), min(month_index(end, now), now)
            if 1950 * 12 <= a <= b:
                # End months count inclusively. A year-only range measures the difference.
                months.update(range(a, b + int(len(end) != 4 or a == b)))
        if months:
            years, source = round(len(months) / 12, 1), "Estimated from non-overlapping work dates"
        elif re.search(
            r"\b(fresher|entry[- ]level|no work experience|recent graduate)\b", text, re.IGNORECASE
        ):
            years, source = 0, "Entry-level wording"
        else:
            return None, "Unknown", "Add a date range to each position, e.g. Jun 2023 – Dec 2024."
    level = "Entry level" if years < 2 else "Mid-level" if years < 5 else "Senior"
    return years, level, source


def score_resume(person, sections, technical, soft, text, pages):
    """Each row carries the raw evidence, point rule and next action."""
    rows = []

    def row(label, points, maximum, evidence, rule, tip):
        rows.append(
            dict(
                label=label,
                points=points,
                maximum=maximum,
                evidence=evidence,
                rule=rule,
                tip=tip if points < maximum else "",
                percent=round(points * 100 / maximum),
            )
        )

    contacts_weight = {"name": 3, "email": 5, "phone": 4, "links": 3}
    missing = [key for key in contacts_weight if not person[key]]
    row(
        "Contact details",
        15 - sum(contacts_weight[k] for k in missing),
        15,
        "Missing " + ", ".join(missing) + "."
        if missing
        else "Name, email, phone and a profile link found.",
        "Name 3, email 5, phone 4, web profile or portfolio 3.",
        "Add " + ", ".join(missing) + " in plain text near the top.",
    )
    weights = {
        "Summary": 5,
        "Experience": 6,
        "Education": 5,
        "Skills": 5,
        "Projects": 2,
        "Certifications": 2,
    }
    absent = [k for k in weights if not sections.get(k)]
    tips = {
        "Summary": "Write a two-sentence summary with your target role and strongest result.",
        "Experience": "Add a dated role, internship or volunteer position under Work experience.",
        "Education": "List your qualification, school and graduation year under Education.",
        "Skills": "Group relevant tools under a Skills heading.",
        "Projects": "Add a project with your contribution, tools and outcome.",
        "Certifications": "If you hold a relevant certification, list its issuer and date.",
    }
    row(
        "Section coverage",
        sum(v for k, v in weights.items() if sections.get(k)),
        25,
        "Missing or empty sections include " + ", ".join(absent) + "."
        if absent
        else "All six sections have content.",
        ", ".join(f"{k} {v}" for k, v in weights.items()) + ". A heading needs content.",
        " ".join(tips[k] for k in absent),
    )
    row(
        "Skills",
        2 * (min(7, len(technical)) + min(3, len(soft))),
        20,
        f"Found {len(technical)} technical and {len(soft)} soft skills.",
        "2 points per distinct known skill, up to 7 technical and 3 soft skills.",
        ("Name relevant tools you used in projects. " if len(technical) < 7 else "")
        + ("Describe collaboration or leadership in an accomplishment." if len(soft) < 3 else ""),
    )
    work = "\n".join(sections.get(label, "") for label in ("Experience", "Projects"))
    verbs = sorted({word.lower() for word in VERBS.findall(work)})
    metrics = set(" ".join(m.lower().split()) for m in METRIC.findall(work))
    row(
        "Impact",
        3 * min(len(verbs), 3) + 8 * min(len(metrics), 2),
        25,
        f"{len(verbs)} distinct action verbs and {len(metrics)} quantified result{'' if len(metrics) == 1 else 's'} in experience and projects.",
        "3 points per distinct action verb (up to 9), 8 per distinct number with a unit or currency (up to 16).",
        ("Start bullets with precise verbs like Built, Designed or Led. " if len(verbs) < 3 else "")
        + (
            "Quantify another result with a verified time saving, percentage or user count."
            if len(metrics) == 1
            else "Add two measurable outcomes, such as hours saved or users supported."
            if not metrics
            else ""
        ),
    )
    words = len(text.split())
    long_lines = sum(len(line.split()) > 60 for line in text.splitlines())
    effective_pages = pages if pages is not None else max(1, (words + 499) // 500)
    points = 5 if 200 <= words <= 900 else 2 if 100 <= words <= 1200 else 0
    points += (5 if effective_pages <= 2 else 0) + (5 if not long_lines else 0)
    row(
        "Readability",
        points,
        15,
        f"{words} words, {effective_pages} {'estimated ' if pages is None else ''}page{'s' if effective_pages != 1 else ''}, {long_lines} long text blocks.",
        "200–900 words earns 5 (100–199 or 901–1,200 earns 2). Up to two pages earns 5. No extracted line over 60 words earns 5. DOCX uses about 500 words per page.",
        (
            "Expand relevant projects with results to reach 200 words. "
            if words < 200
            else "Trim older roles and repeated points to stay under 900 words. "
            if words > 900
            else ""
        )
        + ("Keep the most relevant content on one or two pages. " if effective_pages > 2 else "")
        + ("Split long paragraphs into short bullets." if long_lines else ""),
    )
    return rows


def analyze(text, pages=None, extras=(), issues=()):
    lines = text.splitlines()
    sections = split_sections(lines)
    name, title = identity([line.strip() for line in lines if line.strip()])
    email, phone, links = contacts("\n".join([text, *extras]))
    years, level, source = experience(text, sections)
    education = (
        sections.get("Education") or "\n".join(line for line in lines if DEGREE.search(line))[:1600]
    )
    person = dict(
        name=name,
        title=title,
        email=email,
        phone=phone,
        links=links,
        years=years,
        level=level,
        source=source,
        education=education,
    )
    technical, soft = find_skills(text)
    rows = score_resume(person, sections, technical, soft, text, pages)
    issues = list(issues)
    if "\ufffd" in text or "(cid:" in text:
        issues.append("Unreadable characters detected. Export again using embedded text fonts.")
    if pages and pages > 2:
        issues.append("More than two pages detected. Trim repeated or older material.")
    if not any(sections.get(k) for k in HEADINGS if k != "Other"):
        issues.append("No standard section headings found. Use plain headings on separate lines.")
    if text.count("•") > 0 and any(line.count("•") >= 3 for line in lines):
        issues.append("Several bullets share one line. Put each achievement on a separate line.")
    fmt = max(0, 20 - 5 * len(issues))
    rows.insert(
        0,
        dict(
            label="Formatting",
            points=fmt,
            maximum=20,
            percent=fmt * 5,
            evidence=f"{len(issues)} detected formatting risks."
            if issues
            else "No flagged formatting issues in the extracted document.",
            rule="Start with 20. Deduct 5 per detected layout or text risk, down to zero.",
            tip=" ".join(issues),
        ),
    )
    score = round(100 * sum(r["points"] for r in rows) / 120)
    categories = [
        ("Formatting", fmt * 5),
        ("Content completeness", round(100 * (rows[1]["points"] + rows[2]["points"]) / 40)),
        ("Keyword relevance", rows[3]["percent"]),
        ("Readability", rows[5]["percent"]),
        ("Impact", rows[4]["percent"]),
    ]
    label = (
        "Excellent"
        if score >= 90
        else "Strong"
        if score >= 75
        else "Fair"
        if score >= 55
        else "Needs work"
    )
    checks = {k: bool(sections.get(k)) for k in HEADINGS if k != "Other"}
    return dict(
        person=person,
        technical=technical,
        soft=soft,
        sections=checks,
        score=score,
        label=label,
        rows=rows,
        categories=categories,
        text=text,
        pages=pages,
        words=len(text.split()),
        roles=rank_roles(set(technical + soft), education, years),
    )
