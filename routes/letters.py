from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from models import Letter, Resume, db, record
from services.builder import blocks
from services.cover import LETTER_STYLES, generate, letter_blocks

from .common import download, field

letters = Blueprint("letters", __name__, url_prefix="/letters")


def style():
    name = field("template")
    if name not in LETTER_STYLES:
        raise ValueError("Unknown letter template.")
    return name


@letters.route("", methods=["GET", "POST"])
@login_required
def index():
    if request.method == "POST":
        resume = Resume.get(request.form.get("resume_id", type=int))
        if not blocks(resume.content):
            raise ValueError("Fill in the selected resume first.")
        role, company, manager = field("role"), field("company"), field("manager", required=False)
        contact, body = generate(resume.content, role, company, manager)
        letter = Letter(
            owner_id=current_user.id,
            role=role,
            company=company,
            manager=manager,
            contact=contact,
            body=body,
            template=style(),
        )
        db.session.add(letter)
        record("Created cover letter", company)
        db.session.commit()
        return redirect(url_for("letters.edit", ident=letter.id))
    return render_template(
        "letters.html",
        docs=Resume.mine().all(),
        letters=Letter.mine().all(),
        options_list=LETTER_STYLES,
    )


@letters.route("/<int:ident>", methods=["GET", "POST"])
@login_required
def edit(ident):
    letter = Letter.get(ident)
    if request.method == "POST":
        letter.body = field("body", 20000)
        letter.template = style()
        record("Edited cover letter", letter.company)
        db.session.commit()
        ext = request.form.get("download")
        if ext:
            return download(
                letter.company + " Cover Letter",
                letter.template,
                letter_blocks(letter.contact, letter.body),
                ext,
            )
        flash("Cover letter saved.")
        return redirect(url_for("letters.edit", ident=ident))
    return render_template("letter.html", letter=letter, options_list=LETTER_STYLES)


@letters.post("/<int:ident>/delete")
@login_required
def delete(ident):
    db.session.delete(Letter.get(ident))
    db.session.commit()
    return redirect(url_for("letters.index"))
