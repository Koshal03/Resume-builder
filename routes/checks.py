from flask import (
    Blueprint,
    abort,
    current_app,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required

from models import Resume, Review, db, record
from services.analyzer import analyze
from services.builder import blocks
from services.documents import render_file
from services.jobs import compare
from services.parser import extract, upload

from .common import field

checks = Blueprint("checks", __name__)


def source():
    mode = field("source")
    if mode == "saved":
        doc = Resume.get(request.form.get("resume_id", type=int))
        items = blocks(doc.content)
        if not items:
            raise ValueError("Add content to this resume first.")
        raw = render_file(doc.content["template"], items, "pdf", doc.name)
        return doc.name, extract("resume.pdf", raw)
    if mode == "paste":
        text = field("text", 80000)
        if len(text) < 12:
            raise ValueError("Paste more of the resume before continuing.")
        return "Pasted resume", (text, None, [], [])
    if mode == "upload":
        if len(request.files.getlist("resume")) != 1:
            raise ValueError("Choose one document.")
        return upload(request.files["resume"])
    raise ValueError("Choose a resume source.")


@checks.route("/checks/<kind>", methods=["GET", "POST"])
@login_required
def index(kind):
    if kind not in ("ats", "jobs"):
        abort(404)
    if kind == "jobs" and not current_app.config["JOB_MATCHER_ENABLED"]:
        if request.method == "POST":
            abort(403, "Job Matcher is a read-only preview.")
        return render_template(
            "job_preview.html",
            kind=kind,
            history=Review.recent(kind).all(),
            docs=Resume.mine().all(),
        )
    if request.method == "POST":
        filename, document = source()
        if kind == "ats":
            data, name, description = analyze(*document), filename, ""
        else:
            description = field("description", 30000, required=False)
            keywords = field("keywords", 3000, required=False)
            data = compare(document, description, keywords)
            fallback = description.splitlines()[0] if description else ", ".join(data["manual"])
            name = field("job", 150, False) or fallback[:80]
        row = Review(
            owner_id=current_user.id,
            kind=kind,
            name=name,
            source=filename,
            result=data,
            description=description,
        )
        db.session.add(row)
        record("Checked ATS compatibility" if kind == "ats" else "Matched job description", name)
        db.session.commit()
        return redirect(url_for("checks.result", ident=row.id))
    return render_template(
        "checks.html",
        kind=kind,
        history=Review.recent(kind).all(),
        docs=Resume.mine().all(),
        selected=request.args.get("resume_id", type=int),
    )


@checks.get("/results/<int:ident>")
@login_required
def result(ident):
    row = Review.get(ident)
    if row.kind == "jobs" and not current_app.config["JOB_MATCHER_ENABLED"]:
        return redirect(url_for("checks.index", kind="jobs"))
    return render_template(
        "report.html", row=row, kind=row.kind, a=row.result, p=row.result.get("person")
    )


@checks.post("/results/<int:ident>/delete")
@login_required
def delete(ident):
    row = Review.get(ident)
    kind = row.kind
    if kind == "jobs" and not current_app.config["JOB_MATCHER_ENABLED"]:
        abort(403, "Job Matcher is a read-only preview.")
    db.session.delete(row)
    db.session.commit()
    return redirect(url_for("checks.index", kind=kind))
