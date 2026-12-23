from flask import (
    Blueprint,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required

from models import Activity, Resume, Snapshot, db, now, record
from services.builder import (
    CORE,
    LIMIT,
    SCHEMA,
    SECTION_KEYS,
    STYLES,
    blocks,
    completion,
    missing_fields,
    new_resume,
    validate,
)
from services.documents import layout
from services.profiles import MAX_LINKS, PLATFORMS

from .common import download, field

resumes = Blueprint("resumes", __name__, url_prefix="/resumes")


@resumes.get("")
@login_required
def index():
    return render_template("resumes.html", docs=Resume.mine().all())


@resumes.post("/new")
@login_required
def create():
    sample = request.form.get("sample") == "1"
    template = request.form.get("template", current_user.default_template)
    if template not in STYLES:
        raise ValueError("Unknown template.")
    user = current_user
    name = "Sample · Data Analyst" if sample else field("name", 130, False) or "Untitled resume"
    content = new_resume(
        template, user.name if user.prefill else "", user.email if user.prefill else "", sample
    )
    doc = Resume(owner_id=user.id, name=name, content=content)
    db.session.add(doc)
    record("Created resume", name)
    db.session.commit()
    return redirect(url_for("resumes.edit", ident=doc.id))


def paper(data):
    return render_template("_paper.html", items=list(layout(data["template"], blocks(data))))


@resumes.get("/<int:ident>")
@login_required
def view(ident):
    doc = Resume.get(ident)
    versions = Snapshot.query.filter_by(resume_id=doc.id).order_by(Snapshot.id.desc()).all()
    return render_template("view.html", doc=doc, paper=paper(doc.content), versions=versions)


@resumes.get("/<int:ident>/edit")
@login_required
def edit(ident):
    doc = Resume.get(ident)
    content = validate(doc.content)
    rules = dict(
        core=CORE,
        fields=SECTION_KEYS,
        platforms=PLATFORMS,
        maxLinks=MAX_LINKS,
        missing=missing_fields(content),
    )
    return render_template(
        "editor.html",
        doc=doc,
        content=content,
        rules=rules,
        schema=SCHEMA,
        limit=LIMIT,
        paper=paper(content),
    )


@resumes.post("/<int:ident>/save")
@login_required
def save(ident):
    doc = Resume.get(ident)
    payload = request.get_json()
    if not isinstance(payload, dict) or payload.get("revision") != doc.revision:
        abort(409, "This resume changed in another tab. Reload to see its latest version.")
    content = validate(payload.get("content"))
    html = paper(content)
    if content != doc.content:
        doc.content = content
        doc.updated = now()
        last = Activity.mine().first()
        if (
            not last
            or last.action != "Edited resume"
            or last.name != doc.name
            or (now() - last.updated).total_seconds() > 600
        ):
            record("Edited resume", doc.name)
        else:
            last.updated = now()
        db.session.commit()
    return jsonify(
        revision=doc.revision,
        html=html,
        progress=completion(content),
        missing=missing_fields(content),
    )


@resumes.post("/<int:ident>/<action>")
@login_required
def manage(ident, action):
    doc = Resume.get(ident)
    target = url_for("resumes.index")
    if action == "rename":
        doc.name = field("name", 130)
        record("Renamed resume", doc.name)
    elif action == "duplicate":
        copy = Resume(
            owner_id=current_user.id, name=doc.name[:120] + " (copy)", content=doc.content
        )
        db.session.add(copy)
        record("Duplicated resume", copy.name)
    elif action == "delete":
        db.session.delete(doc)
        record("Deleted a resume", "")
    elif action in ("snapshot", "restore"):
        if action == "snapshot":
            label = field("label", 140, False) or "Manual version"
        else:
            version = Snapshot.query.filter_by(
                id=request.form.get("version", type=int), resume_id=doc.id
            ).first_or_404()
            label = "Before restoring version " + str(version.id)
        db.session.add(Snapshot(resume_id=doc.id, label=label, content=doc.content))
        if action == "restore":
            doc.content = version.content
            doc.updated = now()
        record("Saved version" if action == "snapshot" else "Restored version", doc.name)
        target = url_for("resumes.view", ident=ident)
    else:
        abort(404)
    db.session.commit()
    flash("Resume updated." if action != "delete" else "Resume and its versions deleted.")
    return redirect(target)


@resumes.get("/<int:ident>/download/<extension>")
@login_required
def export(ident, extension):
    doc = Resume.get(ident)
    if missing := missing_fields(doc.content):
        abort(
            422,
            "Complete these items in the editor before downloading. "
            + ", ".join(label for _, label in missing),
        )
    return download(doc.name, doc.content["template"], blocks(doc.content), extension)
