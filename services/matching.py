"""Transparent keyword matching. Extend ROLES and ALIASES together."""

import re

# title, icon, curriculum keywords, experience target in years, skill checklist, focus
ROLES = [
    (
        "Data Analyst",
        "chart-no-axes-combined",
        "data|statistics|economics|math|computer|analytics|business",
        1,
        "SQL|Excel|Python|Tableau|Power BI|Statistics|Data visualization|Pandas|R",
        "turn raw data into reports and decisions",
    ),
    (
        "Business Intelligence Analyst",
        "chart-pie",
        "business|analytics|computer|engineering|economics|data",
        2,
        "SQL|Power BI|Tableau|Excel|Data visualization|DAX|ETL|Communication|Statistics",
        "design reporting models and dashboards",
    ),
    (
        "Product Analyst",
        "layers",
        "business|economics|computer|statistics|data|math",
        2,
        "SQL|Python|Excel|Statistics|Tableau|A/B testing|Google Analytics|Communication",
        "measure product changes and customer behavior",
    ),
    (
        "Data Scientist",
        "brain-circuit",
        "computer|data|statistics|physics|math|engineering|artificial intelligence",
        3,
        "Python|SQL|Pandas|NumPy|Statistics|Machine learning|Scikit-learn|TensorFlow|Data visualization|A/B testing",
        "model patterns and evaluate predictions",
    ),
    (
        "Data Engineer",
        "database",
        "computer|engineering|information|data|technology",
        2,
        "SQL|Python|ETL|Spark|Airflow|AWS|Databricks|Git|Docker",
        "build and maintain data pipelines",
    ),
    (
        "Machine Learning Engineer",
        "cpu",
        "computer|engineering|data|artificial intelligence|statistics|math",
        2,
        "Python|Machine learning|Scikit-learn|PyTorch|TensorFlow|Docker|FastAPI|Git|NumPy",
        "train models and serve predictions",
    ),
    (
        "Software Developer",
        "code-xml",
        "computer|engineering|information|software|technology",
        1,
        "Python|Java|JavaScript|C++|Git|SQL|Data structures|Testing|Problem solving",
        "build and test reliable software",
    ),
    (
        "Frontend Developer",
        "panels-top-left",
        "computer|design|software|engineering|information|technology",
        1,
        "HTML|CSS|JavaScript|React|TypeScript|Git|Responsive design|REST APIs",
        "build responsive interfaces",
    ),
    (
        "Backend Developer",
        "server",
        "computer|engineering|information|software|technology",
        2,
        "Python|Java|SQL|REST APIs|Flask|Django|Node.js|Git|Docker|PostgreSQL",
        "develop APIs and database-backed services",
    ),
    (
        "Full Stack Developer",
        "braces",
        "computer|engineering|information|software|technology",
        2,
        "HTML|CSS|JavaScript|React|Node.js|REST APIs|SQL|Git|MongoDB",
        "connect interfaces to server-side services",
    ),
    (
        "QA Engineer",
        "list-checks",
        "computer|engineering|information|software|technology",
        1,
        "Testing|Selenium|Postman|Jira|SQL|Python|Playwright|Test cases",
        "test releases and track defects",
    ),
    (
        "UI/UX Designer",
        "pen-tool",
        "design|arts|psychology|interaction|computer|media",
        1,
        "Figma|Wireframing|Prototyping|User research|Usability testing|Design systems|UI design|Communication",
        "research user needs and prototype interfaces",
    ),
    (
        "DevOps Engineer",
        "cloud",
        "computer|engineering|information|software|technology",
        2,
        "Linux|Docker|Kubernetes|AWS|Terraform|CI/CD|Git|Bash|Jenkins",
        "automate builds and operate cloud services",
    ),
    (
        "Business Analyst",
        "clipboard-list",
        "business|finance|economics|management|computer|commerce",
        1,
        "Excel|SQL|Power BI|Requirements gathering|Jira|Communication|Problem solving|Agile",
        "translate stakeholder needs into delivery plans",
    ),
    (
        "Salesforce Developer",
        "cloud-cog",
        "computer|engineering|information|software|technology",
        1,
        "Salesforce|Apex|SOQL|Lightning Web Components|JavaScript|REST APIs|Git",
        "customize CRM workflows and integrations",
    ),
    (
        "Digital Marketing Specialist",
        "megaphone",
        "marketing|business|media|communication|commerce",
        1,
        "SEO|Google Analytics|Google Ads|Content marketing|Social media|Excel|Communication",
        "plan campaigns and track audience growth",
    ),
    (
        "Project Coordinator",
        "calendar-check",
        "management|business|engineering|commerce",
        1,
        "Agile|Jira|Project management|Excel|Communication|Teamwork|Time management|Leadership",
        "coordinate teams, timelines and deliverables",
    ),
]
SOFT = {
    "Communication",
    "Leadership",
    "Teamwork",
    "Problem solving",
    "Adaptability",
    "Time management",
    "Collaboration",
    "Critical thinking",
    "Creativity",
    "Mentoring",
    "Presentation",
    "Attention to detail",
    "Negotiation",
    "Empathy",
    "Organization",
}
ALIASES = {
    "Python": ["python3"],
    "JavaScript": ["js", "es6"],
    "TypeScript": ["ts"],
    "Node.js": ["nodejs", "node js"],
    "React": ["react.js", "reactjs"],
    "Excel": ["ms excel", "microsoft excel"],
    "Power BI": ["powerbi"],
    "Data visualization": ["data visualisation", "data viz", "visualizations"],
    "Statistics": ["statistical analysis", "statistical modeling"],
    "Machine learning": ["ml"],
    "Scikit-learn": ["sklearn", "scikit learn"],
    "REST APIs": ["REST", "REST API", "RESTful", "RESTful APIs", "RESTful API"],
    "PostgreSQL": ["postgres"],
    "SQL": ["MySQL", "PostgreSQL", "SQLite", "T-SQL"],
    "Spark": ["pyspark", "apache spark"],
    "A/B testing": ["ab testing", "a/b tests"],
    "AWS": ["amazon web services"],
    "Kubernetes": ["k8s"],
    "CI/CD": ["ci cd", "continuous integration"],
    "Problem solving": ["problem-solving"],
    "Communication": ["communication skills", "communications"],
    "Teamwork": ["team player", "team work"],
    "Leadership": ["team leadership"],
    "Data structures": ["dsa", "algorithms"],
    "Testing": ["software testing", "unit tests", "pytest", "qa"],
    "Wireframing": ["wireframes"],
    "Prototyping": ["prototypes"],
    "UI design": ["ui/ux", "user interface design"],
    "Lightning Web Components": ["LWC"],
    "Google Analytics": ["GA4"],
    "NLP": ["natural language processing"],
    "HTML": ["html5"],
    "CSS": ["css3"],
    "Git": ["version control with git"],
    "Express.js": ["expressjs"],
    "Vue.js": ["vue", "vuejs"],
    "Test cases": ["test plans", "test case"],
    "Bash": ["shell scripting"],
}
EXTRA = {
    "C",
    "C#",
    ".NET",
    "Go",
    "Ruby",
    "Rust",
    "Kotlin",
    "Swift",
    "PHP",
    "Android",
    "Azure",
    "GCP",
    "MySQL",
    "SQLite",
    "Angular",
    "Next.js",
    "Tailwind CSS",
    "Sass",
    "Spring Boot",
    "Redis",
    "GraphQL",
    "Matplotlib",
    "Seaborn",
    "Deep learning",
    "Computer vision",
    "Hadoop",
    "Kafka",
    "Snowflake",
    "SAP",
    "Scrum",
    "GitHub",
    "Photoshop",
    "Illustrator",
    "Canva",
    "VBA",
    "Accounting",
    "Financial modeling",
}
VOCAB = SOFT | EXTRA | set(ALIASES) | {s for role in ROLES for s in role[4].split("|")}


def compile_skill(skill):
    terms = [re.escape(t).replace(r"\ ", r"\s+") for t in [skill, *ALIASES.get(skill, [])]]
    flags = 0 if skill in ("R", "C", "Go") else re.IGNORECASE
    return re.compile(r"(?<![\w+#])(?:" + "|".join(terms) + r")(?![\w+#])", flags)


PATTERNS = {skill: compile_skill(skill) for skill in sorted(VOCAB)}


def find_skills(text):
    # URLs, email addresses and their user names are not evidence of proficiency.
    text = re.sub(
        r"(?<!\S)\S*(?:@|://|github\.com/|linkedin\.com/)\S*", " ", text, flags=re.IGNORECASE
    )
    positions = {}
    for skill, pattern in PATTERNS.items():
        match = pattern.search(text)
        if match:
            positions[skill] = match.start()
    ordered = sorted(positions, key=positions.get)
    return [s for s in ordered if s not in SOFT], [s for s in ordered if s in SOFT]


def rank_roles(skills, education, years):
    results = []
    for title, icon, fields, target, checklist, focus in ROLES:
        expected = checklist.split("|")
        matched = [s for s in expected if s in skills]
        missing = [s for s in expected if s not in skills]
        skill_points = round(80 * len(matched) / len(expected))
        edu_points = 10 if re.search(r"\b(?:" + fields + ")", education, re.IGNORECASE) else 0
        exp_points = round(10 * min(1, (years or 0) / target))
        score = skill_points + edu_points + exp_points
        if matched:
            reason = (
                f"{', '.join(matched[:3])} {'help' if len(matched) > 1 else 'helps'} you {focus}."
            )
        else:
            reason = f"This role focuses on how to {focus}. No listed skills matched yet."
        results.append(
            dict(
                title=title,
                icon=icon,
                matched=matched,
                missing=missing,
                score=score,
                skills=skill_points,
                edu=edu_points,
                exp=exp_points,
                target=target,
                reason=reason,
                total=len(expected),
            )
        )
    results.sort(key=lambda r: (r["score"], len(r["matched"])), reverse=True)
    return results[:5]
