"""Integration tests with real CSRF checks, real exports and a temporary SQLite DB."""

import re
import unittest
from html.parser import HTMLParser
from io import BytesIO

from docx import Document
from pypdf import PdfReader, PdfWriter

from app import create_app
from models import Activity, Letter, Resume, Review, Snapshot, User
from services.analyzer import analyze
from services.builder import (
    SCHEMA,
    STYLES,
    blocks,
    completion,
    missing_fields,
    new_resume,
    personal,
    validate,
)
from services.documents import render_file
from services.jobs import compare
from services.parser import MAX_BYTES, extract

MIME = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
PASS = "some-demo-password"


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.gets, self.posts, self.ids = set(), set(), []

    def handle_starttag(self, tag, attrs):
        row = dict(attrs)
        if row.get("id"):
            self.ids.append(row["id"])
        if tag in ("a", "link", "script", "img", "use"):
            if url := row.get("href", row.get("src")):
                self.gets.add(url.split("#")[0])
        if tag == "form" and "action" in row:
            self.posts.add(row["action"])


class TestWorkspace(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "only-for-tests",
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            }
        )
        self.client = self.app.test_client()
        self.register(self.client, "mira@example.org")

    @staticmethod
    def token(client):
        page = client.get("/login", follow_redirects=True)
        return re.search(r'name="csrf-token" content="([^"]+)"', page.text)[1]

    def register(self, client, email):
        result = client.post(
            "/register",
            data=dict(csrf_token=self.token(client), name="Mira Singh", email=email, password=PASS),
        )
        self.assertEqual(result.status_code, 302)

    def post(self, path, expected=302, client=None, **data):
        client = client or self.client
        result = client.post(path, data=dict(csrf_token=self.token(client), **data))
        result.request.environ["wsgi.input"].close()
        self.assertEqual(result.status_code, expected, (path, result.data[:100]))
        return result

    def sample(self):
        self.post("/resumes/new", sample="1")

    def save(self, content, revision, status=200):
        result = self.client.post(
            "/resumes/1/save",
            json={"revision": revision, "content": content},
            headers={"X-CSRFToken": self.token(self.client)},
        )
        self.assertEqual(result.status_code, status, result.data[:80])
        return result.get_json()

    def test_read_only_matcher(self):
        self.assertFalse(self.app.config["JOB_MATCHER_ENABLED"])
        self.sample()
        self.post("/checks/jobs", 403, source="saved", resume_id=1, keywords="SQL")
        page = self.client.get("/checks/jobs").text.split("<main>")[1].split("</main>")[0]
        self.assertIn("For Future Development", page)
        self.assertNotIn("<form", page)
        self.assertNotIn("href=", re.sub(r"<use [^>]+>", "", page))
        for tag in re.findall(r"<(?:button|input|textarea|select)\b[^>]*>", page):
            self.assertIn("disabled", tag)
        self.app.config["JOB_MATCHER_ENABLED"] = True
        self.post("/checks/jobs", source="saved", resume_id=1, keywords="SQL")
        self.app.config["JOB_MATCHER_ENABLED"] = False
        self.assertEqual(self.client.get("/results/1").status_code, 302)
        self.post("/results/1/delete", 403)
        with self.app.app_context():
            self.assertEqual(Review.query.count(), 1)
        self.post("/checks/ats", source="saved", resume_id=1)

    def test_required_fields_drafts_and_export(self):
        self.post("/resumes/new")
        empty = new_resume("Modern")
        self.assertEqual(len(missing_fields(empty)), 11)
        self.assertEqual(completion(empty), 0)
        draft = new_resume("Modern", example=True)
        personal(draft)["links"] = [{"platform": "Custom", "url": "javascript:alert(1)"}]
        result = self.save(draft, 1)
        self.assertEqual(result["progress"], 91)
        self.assertNotIn('href="javascript:', result["html"])
        for ext in ("pdf", "docx"):
            self.assertEqual(self.client.get("/resumes/1/download/" + ext).status_code, 422)
        self.post("/checks/ats", source="saved", resume_id=1)
        for key in ("email", "name", "phone", "location", "title", "links"):
            doc = new_resume("Modern", example=True)
            personal(doc)[key] = ""
            self.assertEqual(completion(doc), 91, key)
        for kind in ("experience", "summary", "education", "skills", "projects"):
            doc = new_resume("Modern", example=True)
            doc["sections"] = [s for s in doc["sections"] if s["kind"] != kind]
            self.assertEqual(completion(validate(doc)), 91, kind)

    def test_profile_links_legacy_and_hyperlinks(self):
        doc = new_resume("Modern", example=True)
        personal(doc)["links"] = "linkedin.com/in/demo, github.com/demo"
        doc = validate(doc)
        links = personal(doc)["links"]
        self.assertEqual([row["platform"] for row in links], ["LinkedIn", "GitHub"])
        links.extend(
            [
                dict(platform="Instagram", url="instagram.com/demo"),
                dict(platform="Custom", label="Research", url="https://example.org/p?a=1&b=2"),
            ]
        )
        self.sample()
        result = self.save(doc, 1)
        self.assertEqual(result["progress"], 100)
        self.assertEqual(result["html"].count('target="_blank"'), 4)
        for ext in ("pdf", "docx"):
            raw = self.client.get("/resumes/1/download/" + ext).data
            text, _, _, _ = extract("resume." + ext, raw)
            self.assertIn("Research", text)
            for item in links:
                self.assertIn(item["url"], text)
            if ext == "pdf":
                pdf = PdfReader(BytesIO(raw))
                urls = {
                    ref.get_object()["/A"]["/URI"]
                    for p in pdf.pages
                    for ref in p.get("/Annots", [])
                }
            else:
                urls = {
                    r.target_ref for r in Document(BytesIO(raw)).part.rels.values() if r.is_external
                }
            self.assertIn("https://github.com/demo", urls)
            self.assertIn("https://example.org/p?a=1&b=2", urls)
            self.assertEqual(len(urls), 4)
        self.post("/resumes/1/snapshot", label="My links")
        self.save(new_resume("Modern", example=True), 2)
        self.post("/resumes/1/restore", version="1")
        self.assertIn("Research", self.client.get("/resumes/1").text)

    def test_auth_csrf_password_and_preferences(self):
        self.assertEqual(self.client.post("/resumes/new").status_code, 400)
        self.assertEqual(self.client.post("/resumes/1/save", json={}).status_code, 400)
        self.assertEqual(self.app.test_client().get("/resumes").status_code, 302)
        self.post(
            "/settings",
            action="profile",
            email="user2@example.org",
            name="New Name",
            current_password=PASS,
        )
        self.post("/settings", action="preferences", template="Technical", prefill="on")
        self.post("/settings", action="password", current_password=PASS, password="replacement123")
        self.post("/resumes/new")
        with self.app.app_context():
            user = User.query.one()
            self.assertNotEqual(user.password_hash, "replacement123")
            self.assertTrue(user.check("replacement123"))
            self.assertEqual(Resume.query.one().content["template"], "Technical")
        self.post("/logout")
        self.post("/login", 400, email="user2@example.org", password=PASS)
        self.post("/login", email="user2@example.org", password="replacement123")

    def test_editor_versions_and_cross_account_access(self):
        self.sample()
        self.post("/resumes/1/snapshot", label="First")
        content = new_resume("Classic", example=True)
        content["sections"][0]["rows"][0]["name"] = "<script>alert(1)</script>"
        result = self.save(content, 1)
        self.assertNotIn("<script>", result["html"])
        self.assertEqual(result["progress"], 100)
        self.save(content, 1, 409)
        self.save({"template": "Fake"}, 2, 400)
        self.post("/resumes/1/restore", version="1")
        self.post("/resumes/1/rename", name="Resume for internship")
        self.post("/resumes/1/duplicate")
        self.post("/resumes/2/restore", 404, version="1")
        self.post("/checks/ats", source="saved", resume_id="1")
        self.post("/letters", resume_id=1, template="Modern", role="Analyst", company="Example")
        other = self.app.test_client()
        self.register(other, "other@example.org")
        for path in [
            "/resumes/1",
            "/resumes/1/edit",
            "/resumes/1/download/docx",
            "/results/1",
            "/letters/1",
        ]:
            self.assertEqual(other.get(path).status_code, 404)
        for path in [
            "/resumes/1/delete",
            "/resumes/1/restore",
            "/results/1/delete",
            "/letters/1/delete",
        ]:
            self.post(path, 404, client=other)
        self.post("/checks/ats", 404, client=other, source="saved", resume_id="1")
        with self.app.app_context():
            self.assertEqual(Snapshot.query.count(), 2)
            self.assertEqual(Resume.query.count(), 2)
            self.assertEqual(Resume.query.first().content["template"], "Modern")
        self.post("/resumes/1/delete")
        with self.app.app_context():
            self.assertEqual(Snapshot.query.count(), 0)
            self.assertEqual(Resume.query.count(), 1)

    def test_upload_and_history(self):
        self.app.config["JOB_MATCHER_ENABLED"] = True
        self.sample()
        for ext in MIME:
            export = self.client.get("/resumes/1/download/" + ext)
            self.assertEqual(export.status_code, 200)
            self.assertEqual(export.mimetype, MIME[ext])
            self.assertIn("attachment", export.headers["Content-Disposition"])
            for kind in ["ats", "jobs"]:
                result = self.post(
                    "/checks/" + kind,
                    source="upload",
                    resume=(BytesIO(export.data), "resume." + ext, MIME[ext]),
                    description="Data analyst with Python, Tableau and DAX",
                )
                page = self.client.get(result.location)
                self.assertEqual(page.status_code, 200)
                self.assertIn("Maya Chen", page.text)
        self.post(
            "/checks/jobs",
            source="paste",
            text="John Smith\nSkills: Python, SQL",
            description="Skills: Python, SQL, Tableau, Power BI, R",
        )
        with self.app.app_context():
            self.assertEqual(Review.query.count(), 5)
            self.assertEqual(Review.query.order_by(Review.id.desc()).first().result["score"], 40)
        self.post("/results/1/delete")
        self.assertEqual(self.client.get("/results/1").status_code, 404)

    def test_upload_validation(self):
        for name, mime, data, status in [
            ("resume.pdf", "text/plain", b"no", 400),
            ("resume.txt", "text/plain", b"no", 400),
            ("../cv.pdf", MIME["pdf"], b"invalid", 400),
            ("fake.pdf", MIME["pdf"], b"invalid", 400),
            ("a.docx", MIME["docx"], b"PK\x03\x04bad", 400),
            ("cv.pdf", MIME["pdf"], b"", 400),
            ("big.pdf", MIME["pdf"], b"x" * (MAX_BYTES + 1), 400),
            ("big.pdf", MIME["pdf"], b"x" * (MAX_BYTES + 300000), 413),
        ]:
            self.post("/checks/ats", status, source="upload", resume=(BytesIO(data), name, mime))
        for encrypted in [False, True]:
            pdf, out = PdfWriter(), BytesIO()
            pdf.add_blank_page(300, 500)
            if encrypted:
                pdf.encrypt("password")
            pdf.write(out)
            self.post(
                "/checks/ats",
                400,
                source="upload",
                resume=(BytesIO(out.getvalue()), "scan.pdf", MIME["pdf"]),
            )

    def test_letter_and_account_data_lifecycle(self):
        self.sample()
        self.post("/resumes/1/snapshot", label="v1")
        self.post("/checks/ats", source="saved", resume_id="1")
        self.post(
            "/letters",
            role="Analyst",
            company="Fjord",
            manager="Taylor",
            template="Classic",
            resume_id="1",
        )
        self.assertIn("Dear Taylor", self.client.get("/letters/1").text)
        for ext in MIME:
            result = self.post(
                "/letters/1",
                200,
                template="Corporate",
                body="Dear Taylor,\r\n\r\nLetter body revised for Fjord.\r\n\r\nMira",
                download=ext,
            )
            self.assertIn("Letter body revised", extract("letter." + ext, result.data)[0])
        data = self.post("/settings/export", 200, current_password=PASS).get_json()
        self.assertEqual(len(data["snapshots"]), 1)
        self.assertNotIn("password_hash", data["profile"])
        self.assertNotIn("token", data["profile"])
        self.post("/letters/1/delete")
        self.post("/settings", 400, action="clear", confirm="CLEAR", current_password="wrong")
        self.post("/settings", action="clear", confirm="CLEAR", current_password=PASS)
        with self.app.app_context():
            for model in (Resume, Review, Snapshot, Letter, Activity):
                self.assertEqual(model.query.count(), 0)
            self.assertEqual(User.query.count(), 1)
        self.sample()
        self.post("/resumes/2/snapshot", label="v2")
        self.post("/settings", action="delete", confirm="DELETE", current_password=PASS)
        with self.app.app_context():
            for model in (User, Resume, Review, Snapshot, Letter, Activity):
                self.assertEqual(model.query.count(), 0)

    def test_links_and_template_ids(self):
        self.app.config["JOB_MATCHER_ENABLED"] = True
        self.sample()
        self.post("/checks/ats", source="saved", resume_id=1)
        self.post("/checks/jobs", source="saved", resume_id=1, description="Python, SQL, Excel")
        self.post("/letters", role="Analyst", company="Fjord", template="Creative", resume_id=1)
        pages = [
            "/",
            "/resumes",
            "/resumes/1/edit",
            "/resumes/1",
            "/settings",
            "/letters",
            "/letters/1",
            "/results/1",
            "/results/2",
            "/checks/ats",
            "/checks/jobs",
        ]
        links = set()
        adapter = self.app.url_map.bind("localhost")
        for url in pages:
            page = self.client.get(url)
            self.assertEqual(page.status_code, 200, url)
            parsed = Links()
            parsed.feed(page.text)
            self.assertEqual(len(set(parsed.ids)), len(parsed.ids), url)
            for path in parsed.posts:
                adapter.match(path, method="POST")
            links.update(parsed.gets)
        for link in links:
            if link.startswith(("https://", "http://")):
                continue
            response = self.client.get(link)
            self.assertEqual(response.status_code, 200, link)
            response.close()
        for template in self.app.jinja_env.list_templates():
            self.app.jinja_env.get_template(template)


class TestServices(unittest.TestCase):
    def test_all_layouts_and_sections(self):
        for style in STYLES:
            data = new_resume(style, example=True)
            for kind, (label, _, _, fields) in SCHEMA.items():
                if not any(s["kind"] == kind for s in data["sections"]):
                    data["sections"].append(
                        dict(kind=kind, label=label, rows=[{fields[0][0]: "Example entry"}])
                    )
            data = validate(data)
            for ext in MIME:
                content = render_file(style, blocks(data), ext, "Example")
                text = extract("example." + ext, content)[0]
                self.assertIn("Maya Chen", text)
                self.assertIn("PROJECTS", text)
                self.assertIn("CUSTOM SECTION", text)
                self.assertIn("Data Analyst", text)

    def test_pagination(self):
        items = [("name", "Test Person")]
        for i in range(50):
            items.extend(
                [
                    ("heading", f"Section {i}"),
                    ("entry", "Role"),
                    ("bullet", "• Tested complex reporting across many teams. " * 6),
                ]
            )
        reader = PdfReader(BytesIO(render_file("Modern", items, "pdf", "Long resume")))
        self.assertGreater(len(reader.pages), 2)
        for page in reader.pages:
            self.assertNotRegex(page.extract_text().strip(), r"SECTION \d+$")
        self.assertIn("SECTION 49", reader.pages[-1].extract_text())
        doc = Document(BytesIO(render_file("Modern", items, "docx", "Long resume")))
        self.assertTrue(doc.paragraphs[1].paragraph_format.keep_with_next)

    def test_evidence_and_overlapping_work_dates(self):
        text = (
            "Arun Singh\narun@example.com | +91 98765 43210\nSkills: Python, SQL, Excel, Communication\n"
            "Experience\nJan 2020 - Dec 2021\nJun 2021 - Dec 2022\nBuilt reports for 120 users.\n"
            "Education\nB.Tech in Computer Science\nProjects\nSales analysis"
        )
        result = analyze(text)
        self.assertEqual(result["person"]["years"], 3)
        self.assertEqual(result["person"]["phone"], "+91 98765 43210")
        self.assertTrue(result["sections"]["Projects"])
        self.assertNotIn("Sales analysis", result["person"]["education"])
        self.assertNotIn("R", result["technical"])
        self.assertEqual(len(result["roles"]), 5)
        self.assertEqual(
            result["score"], round(sum(r["points"] for r in result["rows"]) * 100 / 120)
        )
        job = compare((text, None, [], []), "Python SQL Tableau AWS communication")
        self.assertEqual(job["score"], 60)
        self.assertIn("AWS", job["missing"])

    def test_docx_table_flags(self):
        doc = Document()
        doc.add_heading("Candidate Example")
        doc.add_table(rows=1, cols=1).cell(0, 0).text = "Skills: Python, SQL"
        raw = BytesIO()
        doc.save(raw)
        result = analyze(*extract("test.docx", raw.getvalue()))
        self.assertIn("Python", result["technical"])
        self.assertLess(result["rows"][0]["percent"], 100)


if __name__ == "__main__":
    unittest.main()
