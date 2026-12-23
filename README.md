# Resume Builder

Resume Builder is a local Flask workspace for resumes, ATS checks, role suggestions, a read-only Job Matcher preview and editable cover letters. All parsing, scoring, previews and exports run locally. There are no API keys, remote fonts, analytics scripts or model downloads.

## Upgrade an existing Resume-builder folder

1. Stop the server with Ctrl+C. Make a private backup of the existing project and its instance directory.
2. Extract this archive to a separate location. Copy the contents of the extracted Resume-builder folder into your existing Resume-builder folder, merging the subfolders and replacing the matching project files. Keep your existing .venv and instance directories. If you made local edits, compare them with the updated files first.
3. Restart the server with your existing virtual environment. Refresh the editor with Ctrl+F5. This version uses the same database schema and dependencies.

Profile links are now separate labelled rows. Use Add profile link to include several sites. Choose Custom for any other label. The editor reads older link text and converts it when edits are saved. Work experience, education and projects each need their own entry. Use a genuine internship or placement under work experience if appropriate. Drafts still autosave even while incomplete. Only complete resumes can be downloaded.

## 1. Run locally

Use 64-bit CPython 3.12 for the tested setup. Use a modern browser with JavaScript and cookies enabled. Extract the ZIP, open a terminal in the directory that contains the extracted Resume-builder folder, and run the commands for your OS. If you already see app.py, skip the first command.

### Windows PowerShell or Command Prompt

```powershell
cd Resume-builder
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

If the Windows launcher is unavailable, use `python -m venv .venv` with your Python 3.12 installation. The explicit interpreter paths above work without enabling PowerShell activation scripts.

### Linux and macOS

```bash
cd Resume-builder
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Use `python3.12` for the environment command if you have multiple versions. On Debian or Ubuntu, install the matching venv package if needed, for example `sudo apt install python3-venv`.

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) and choose **Create account**. Use your own email and a password with at least 10 characters. No preconfigured credentials or email verification service are included. Press Ctrl+C in the terminal to stop. On subsequent runs, only the last command is needed.

If port 5000 is in use, set `$env:PORT = "5050"` in PowerShell, `set PORT=5050` in Command Prompt or `export PORT=5050` on Linux/macOS, then restart and open [http://127.0.0.1:5050](http://127.0.0.1:5050). macOS AirPlay Receiver sometimes uses port 5000.

## 2. First walkthrough

1. On the dashboard choose **Try a sample** to create an editable copy using fictional details, or choose **Create resume** to start your own.
2. Fill out the sections and use the arrows to adjust reading order. Add internships, languages, certifications or custom sections from **Add section**. Use the template menu to change the look. Wait for **Saved** before closing the tab.
3. Open **Versions** and save a named snapshot. Make edits and restore an older snapshot to compare. Rename, duplicate or delete documents under **My resumes**.
4. Choose **ATS check** from the editor. Run the check and expand the six scoring rows and five suggested roles. You can also start in **ATS checker** with a PDF, DOCX or pasted text.
5. **Job Matcher** is marked **For Future Development**. Its dashboard, controls and any previous match summaries are read-only. The app rejects job comparison submissions and individual match deletions while the feature is off. The ATS checker's five role recommendations remain available.
6. Open **Cover letters**, choose a saved resume, enter the company and role, then edit the generated letter. Save it or download PDF or DOCX. A letter keeps the contact details captured when it was created.
7. In **Settings**, manage your profile, password, template preferences, dashboard activity visibility, JSON export and data deletion.

## 3. Project structure

```text
Resume-builder/
  app.py                    Flask factory, signed sessions, CSRF, schema initialization
  requirements.txt          Runtime dependencies
  README.md
  .gitignore
  models/
    __init__.py             User, Resume, Snapshot, Review, Letter, Activity and SQLite hooks
  routes/
    __init__.py             Blueprint registration
    account.py              Sign up, sign in, dashboard, settings and data lifecycle
    resumes.py              CRUD, autosave, versions, preview and downloads
    checks.py               ATS, job comparisons, result history
    letters.py              Cover letter creation, editing and downloads
    common.py               Form validation and file responses
  services/
    __init__.py
    builder.py              Section schema, layouts, sample data, completion and content blocks
    parser.py               Upload validation, PDF and Word extraction
    profiles.py             Platform choices, legacy profile rows and web link validation
    analyzer.py             Profile, experience, section detection and scoring
    matching.py             Skills, aliases and 17 role checklists
    jobs.py                 Job-description comparison and evidence
    cover.py                Local letter drafting
    documents.py            Shared typography, multi-page PDF and DOCX rendering
  templates/
    base.html, macros.html, auth.html, dashboard.html, error.html
    resumes.html, editor.html, view.html, _paper.html
    checks.html, job_preview.html, report.html, letters.html, letter.html, settings.html
  static/
    app.css, app.js, editor.js, logo.svg, icons.svg, icons-license.txt
    fonts/
      Inter_400Regular.ttf, Inter_700Bold.ttf, OFL.txt
  tests/
    __init__.py, test_app.py, browser_smoke.py
```

The application creates `instance/workspace.db` and a private random `instance/session.key` on first startup. These files and user records are excluded from the ZIP. An optional `RESUME_BUILDER_SECRET` environment variable overrides the file key. Store a high-entropy private value if setting it. Changing the key invalidates existing signed sessions.

## 4. Scoring and assumptions

| Measure | How to read it |
| --- | --- |
| Resume completion | Eleven equal checks cover full name, professional title, email, phone, location, at least one valid profile URL, professional summary, work experience, education, skills and projects. The dashboard shows the mean across saved resumes. |
| ATS compatibility | Formatting 20, contact 15, section coverage 25, skills 20, impact 25, readability 15. The result is 100 times earned points divided by 120, rounded. Each report shows the evidence, rule and next action. |
| Formatting | Starts at 20. Each detected issue costs 5 points. Signals include blank PDF pages, problematic text extraction, long PDFs, missing standard headings, crowded bullets, Word tables, embedded images and text boxes. This is a partial layout inspection. |
| Content completeness | Contact and section points divided by 40. Summary, work or internships, education, skills, projects and certifications are checked for content. |
| Keyword relevance | Technical and soft skill coverage in the local vocabulary. Up to seven technical and three soft skills receive two points each. |
| Impact and readability | Action verbs and numbers with units in work or projects, plus word count, page count and extracted line length. DOCX and pasted text use an estimate of 500 words per page. |
| Suggested roles | Five highest-ranked profiles. Up to 80 points for skill overlap, 10 for a related study field and 10 for experience relative to the role target. Unknown information earns zero in the corresponding category. |
| Job match (disabled in this release) | Percentage of distinct posting terms found in the resume. Synonyms are normalized. With fewer than five recognized skills, the engine supplements them with frequent non-stopwords, up to ten total terms. Relevant lines and years are shown separately. |

- These deterministic English-language heuristics are for editing guidance. An employer's ATS may use different criteria. Review extracted data, especially names, columns, mixed date formats and unusual headings. A term match cannot verify proficiency. Low-evidence role matches may tie.
- Experience uses a stated number of years in the introduction when available. Otherwise it merges overlapping work months. Entry level is under two years, mid-level is two to under five and senior is five or more. Undated histories can be unknown.
- A4, single-column templates use different fonts, sizes, heading treatments, alignment, spacing and accent colors. Classic, Modern, Minimal, Corporate, Fresher, Technical, Executive, Student, Software Developer, Data Analyst, Data Scientist and Creative are included. Creating with a role-specific default can prioritize relevant sections. Switching an existing document keeps your custom order. Four letter styles share the rendering engine. The live preview is continuous. Final page breaks are calculated on export.
- Profile links support up to 15 rows, HTTP(S) destinations and bare domains. Blank extra URL rows are ignored. Enter a job title, qualification or project name for each started entry in the corresponding section. The editor saves after a short typing pause. Undo and redo use up to 70 in-tab edits and reset on reload. Named snapshots are manual. Restore first snapshots the current content. Versions capture the template and content, excluding the document's management name. Each section supports up to ten entries except the single contact block. Custom sections can repeat, with a limit of 22 sections when adding panels in the editor. Conflicting edits from a second tab are rejected. Copy any unsaved text before reloading a conflicting tab.
- Uploaded files are analysis inputs. They do not populate the editable resume form. Reports keep the extracted text and results, including the posting for job matches. Original upload bytes are discarded after request processing. Scanned images need OCR before upload.
- Letter generation uses details in your resume and the supplied company, role and greeting. Review the draft, confirm every fact and add your own motivation before sending. There is no automated job submission or email service.

## 5. Security and data handling

- Flask-Login uses account-specific session tokens. Passwords are hashed using Werkzeug scrypt. Password changes rotate the token. Flask-WTF validates POST requests, including JSON autosaves. Cookies are HttpOnly and SameSite=Lax. State-changing operations use POST.
- Queries restrict documents to the signed-in account. Snapshots are checked through their parent resume. SQLite foreign keys and cascading deletion are enabled on every connection. SQLAlchemy revision checks protect resume edits.
- Uploads require matching extensions, MIME types and file structure. The accepted types are `application/pdf` and `application/vnd.openxmlformats-officedocument.wordprocessingml.document`. Path-like filenames, macro-enabled DOCX files, encrypted files, empty files and unreadable scans are rejected. Limits are 5 MiB per file, 12 PDF pages, 100,000 extracted characters and 30 MiB of expanded DOCX contents across up to 1,200 archive members. No upload path is constructed from a user's filename.
- Data is kept in a local, unencrypted SQLite file. Protect the project directory and any exported JSON or documents. Deleting a resume removes its versions. Independent analyses, letters and previous activity entries remain until separately deleted or cleared. Clearing the workspace retains credentials and preferences. Account deletion removes all linked database records. Separate backups and downloads are outside the app's control.
- This setup is for local use on a trusted computer. It binds to loopback with debug disabled. Before any public deployment, use a production WSGI server with HTTPS and secure cookies, enforce login throttling, add account recovery, isolate document parsers with resource limits, and configure access controls and backups. The local project does not implement public hosting, an email reset service, malware scanning or OCR.
- SQLAlchemy creates missing tables at startup. For later schema changes, use reviewed Alembic migrations and back up the database first.

## 6. Tests and platform notes

Run from the extracted project root. These tests create separate temporary databases.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

```bash
.venv/bin/python -m unittest discover -s tests -v
```

The suite covers authentication, CSRF, account boundaries, CRUD, revision conflicts, snapshot restore, cascading deletion, upload validation, score arithmetic, date overlap, role ranking, job comparison, all template exports, pagination, Word table flags, letter editing, JSON export, Jinja templates and internal routes.

For the optional browser test, use the virtual environment's Python in place of `python` in these commands. Playwright and Chromium are only needed for this test.

```bash
python -m pip install playwright
python -m playwright install chromium
python -m tests.browser_smoke
```

If a compatible Chromium binary is already installed, set `CHROMIUM_PATH` to its absolute path and skip the browser installation. The browser test uses a temporary local server, checks narrow and wide screens and compares the score before and after a PDF round trip.

ReportLab writes selectable text using the included Inter fonts and standard PDF fonts. Microsoft Word, LibreOffice, GTK, wkhtmltopdf and Chromium are unnecessary for exports. Word processors may substitute fonts or repaginate a DOCX. Scripts outside the bundled font coverage and complex text shaping require an appropriate font and renderer. The tested platform was Linux with CPython 3.12 and Chromium. Windows and macOS commands are supplied for local use. If pip cannot find compatible binary wheels for lxml or Pillow, use a supported 64-bit CPython build and update pip first.

## 7. Extending the project

- Add a skill alias or role in `services/matching.py`. Include a field-of-study expression, an experience target, a skill checklist and a suitable icon from the sprite. Add a regression test for ranking.
- Add document sections in `services/builder.py`. The editor reads the schema from Jinja. Adjust the shared block converter and recognized heading aliases in `services/analyzer.py` for new fields.
- Add a style in `STYLES` and test its preview, PDF extraction and DOCX output. Set default ordering for new resumes there. Extend `LETTER_STYLES` for additional letter designs.
- The Job Matcher preview is controlled by JOB_MATCHER_ENABLED in app.py. The public default is False. Regression tests also exercise the retained matching algorithm with the flag on.
- Adjust scoring in `services/analyzer.py` and job-specific terms in `services/jobs.py`. Update explanations and tests when weights change. Historical reports keep their original results.

Bundled Inter fonts are covered by the SIL Open Font License in the fonts directory. The icon sprite uses Lucide icons with the included license notices.