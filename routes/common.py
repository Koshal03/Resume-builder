import re
from io import BytesIO

from flask import abort, request, send_file
from werkzeug.utils import secure_filename

from services.documents import render_file


def field(key, limit=120, required=True):
    value = request.form.get(key, "").replace("\r\n", "\n").strip()
    if (
        (required and not value)
        or len(value) > limit
        or re.search(r"[\x00-\x08\x0b-\x1f\x7f]", value)
    ):
        raise ValueError(
            f"Check {key.replace('_', ' ')}. Use {'1' if required else '0'} to {limit} characters."
        )
    return value


def download(name, template, blocks, extension):
    mimes = {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }
    if extension not in mimes:
        abort(404)
    raw = render_file(template, blocks, extension, name)
    filename = (secure_filename(name)[:100] or "Document") + "." + extension
    return send_file(
        BytesIO(raw), mimetype=mimes[extension], as_attachment=True, download_name=filename
    )
