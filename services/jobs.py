"""Predictable skill coverage, literal domain terms and evidence from work history."""

import re
from collections import Counter

from .analyzer import analyze, split_sections
from .matching import ALIASES, PATTERNS, compile_skill, find_skills

STOP = set(
    """with that this from have will your about work role years year experience looking
candidates candidate strong required preferred seeking team teams must responsibilities include
skills working knowledge ability position company qualifications minimum more their need needs
plus possess able such should ideal good join using opportunity help like hiring want benefits
based degree bachelor related field develop well other people equal including seeking understanding
proven excellent environment duties building build into best least within across tools technical
ensure maintain support meet requirements applications apply familiarity highly relevant
job description make used what create daily maintain provide successful organization job""".split()
)


def parse_keywords(raw):
    """Keep phrases intact and count aliases like PowerBI and Power BI only once."""
    names = {name.casefold(): name for name in PATTERNS}
    for name, aliases in ALIASES.items():
        for alias in aliases:
            names.setdefault(alias.casefold(), name)
    unique = {}
    for part in re.split(r"[,;\n]+", raw):
        term = " ".join(part.split())
        if not term:
            continue
        if len(term) > 80 or not any(c.isalnum() for c in term):
            raise ValueError("Use 1–80 characters per keyword, including a letter or number.")
        term = names.get(term.casefold(), term)
        unique.setdefault(term.casefold(), term)
    if len(unique) > 50:
        raise ValueError("Use up to 50 distinct keywords.")
    return list(unique.values())


def compare(document, description, raw_keywords=""):
    manual = parse_keywords(raw_keywords)
    if not description.strip() and not manual:
        raise ValueError("Enter a job description, custom keywords, or both.")
    text = document[0]
    resume = analyze(*document)
    tech, soft = find_skills(description)
    keywords = list(dict.fromkeys(tech + soft + manual))
    known = set(resume["technical"] + resume["soft"])
    custom = {s: compile_skill(s) for s in manual if s not in PATTERNS}
    plain_text = re.sub(
        r"(?<!\S)\S*(?:@|://|github\.com/|linkedin\.com/)\S*", " ", text, flags=re.I
    )
    known.update(s for s, pattern in custom.items() if pattern.search(plain_text))
    # For sparse/non-technical descriptions supplement the skill vocabulary with literal terms.
    terms = []
    if not manual and len(keywords) < 5:
        unused = description.lower()
        for skill in keywords:
            unused = PATTERNS[skill].sub(" ", unused)
        words = [w for w in re.findall(r"\b[a-z][a-z-]{3,}\b", unused) if w not in STOP]
        terms = [word for word, _ in Counter(words).most_common(10 - len(keywords))]
    if not keywords and not terms:
        raise ValueError(
            "Include concrete responsibilities or required skills in the job description."
        )

    def occurs(term, line):
        if term in custom:
            return bool(custom[term].search(line))
        if term in PATTERNS:
            return bool(PATTERNS[term].search(line))
        return bool(re.search(r"\b" + re.escape(term) + r"\b", line, re.IGNORECASE))

    matched = [s for s in keywords if s in known] + [s for s in terms if occurs(s, text)]
    missing = [s for s in keywords + terms if s not in matched]
    sections = split_sections(text.splitlines())
    evidence = []
    for section in ("Experience", "Projects"):
        lines = []
        for line in sections.get(section, "").splitlines():
            # Rejoin wrapped PDF bullet continuations, preserving the result or metric.
            if (
                lines
                and lines[-1].startswith(("•", "- "))
                and not lines[-1].endswith((".", "!", "?"))
                and not line.startswith(("•", "- "))
                and "|" not in line
            ):
                lines[-1] += " " + line
            else:
                lines.append(line)
        for line in lines:
            hits = sum(occurs(s, line) for s in matched)
            if hits:
                evidence.append((hits, line[:450]))
    evidence.sort(key=lambda item: -item[0])
    target = re.search(r"\b(\d{1,2})\+?\s*(?:years?|yrs?)\b", description, re.IGNORECASE)
    years = resume["person"]["years"]
    tips = []
    if missing:
        tips.append(
            "Check the requirements for "
            + ", ".join(missing[:4])
            + ". Add evidence for those you know and prioritize the rest for learning."
        )
    if not evidence:
        tips.append(
            "Use a Work experience or Projects heading and show how you applied the requested skills."
        )
    if matched:
        tips.append(
            "Lead with a specific result using "
            + ", ".join(matched[:3])
            + ". Include a verified metric."
        )
    if target and (years is None or years < int(target[1])):
        tips.append(
            "The posting mentions more experience than we found. Clarify dates and relevant internships."
        )
    return dict(
        score=round(100 * len(matched) / (len(matched) + len(missing))),
        matched=matched,
        missing=missing,
        manual=manual,
        terms=terms,
        evidence=[line for _, line in evidence[:5]],
        years=years,
        target=int(target[1]) if target else None,
        tips=tips,
        text=text,
    )
