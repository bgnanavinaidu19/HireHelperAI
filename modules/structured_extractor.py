import json
import re
import hashlib
from openai import OpenAI
from modules.config import (
    logger, 
    OPENROUTER_API_KEY, 
    OPENROUTER_BASE_URL, 
    MAX_TOKENS_EXTRACTION_RESUME,
    MAX_TOKENS_EXTRACTION_JD,
    MAX_RESUME_TEXT_LENGTH,
    MAX_JD_TEXT_LENGTH,
    truncate_text,
    safe_llm_completion
)

client = OpenAI(base_url=OPENROUTER_BASE_URL, api_key=OPENROUTER_API_KEY)

_resume_extraction_cache = {}
_jd_extraction_cache = {}

DEFAULT_RESUME_SCHEMA = {
    "name": "",
    "email": "",
    "phone": "",
    "linkedin": "",
    "github": "",
    "college": "",
    "university": "",
    "education": [],
    "degree": "",
    "branch": "",
    "cgpa": "",
    "percentage": "",
    "graduation_year": "",
    "experience": "",
    "skills": [],
    "programming_languages": [],
    "frameworks": [],
    "databases": [],
    "cloud_devops": [],
    "ai_ml_skills": [],
    "tools_libraries": [],
    "soft_skills": [],
    "projects": [],           # List of objects: [{"name": "", "description": "", "technologies": [], "role": ""}]
    "experience_details": [], # List of objects: [{"title": "", "company": "", "duration": "", "technologies": []}]
    "certifications": [],
    "achievements": [],
    "publications": [],
    "summary": ""
}

DEFAULT_JD_SCHEMA = {
    "required_skills": [],
    "preferred_skills": [],
    "cgpa": "",
    "degree": "",
    "graduation_year": "",
    "experience": ""
}

# Advanced Regex Patterns
EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_PATTERN = re.compile(r"(?:\+\d{1,3}[\s-]?)?\(?\d{2,4}\)?[\s-]?\d{3,4}[\s-]?\d{3,4}")
LINKEDIN_PATTERN = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+", re.I)
GITHUB_PATTERN = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9_-]+", re.I)

CGPA_PATTERN = re.compile(
    r"(?:cgpa|gpa|grade\s*point\s*average|pointer)\s*[:=/\\-\u2013\u2014]?\s*(?:of)?\s*(\d+(?:\.\d{1,2})?)\s*(?:/\s*(?:10|4))?", 
    re.I
)
PERCENTAGE_PATTERN = re.compile(r"(\d{2}(?:\.\d{1,2})?)\s*%", re.I)
YEAR_PATTERN = re.compile(r"\b20[0-3]\d\b")

DEGREES = {
    "B.Tech": ["b.tech", "btech", "bachelor of technology", "b.e.", "b.e", "bachelor of engineering", "bs", "b.s.", "bachelor"],
    "M.Tech": ["m.tech", "mtech", "master of technology", "m.e.", "m.e", "master of engineering", "ms", "m.s.", "master", "mca"],
    "PhD": ["phd", "ph.d", "doctorate", "doctor of philosophy"]
}

BRANCHES = [
    "computer science and engineering", "computer science", "information technology",
    "artificial intelligence", "data science", "electronics and communication",
    "electrical engineering", "mechanical engineering", "civil engineering", "cyber security",
    "software engineering", "data analytics"
]

KNOWN_UNIVERSITIES = [
    "iiit", "iit", "nit", "bits", "university", "institute of technology", "college of engineering",
    "stanford", "mit", "carnegie mellon", "harvard", "berkeley", "oxford", "cambridge"
]


def _clean_json_str(t):
    if not t:
        return ""
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m:
        return m.group(1).strip()
    start = t.find('{')
    end = t.rfind('}')
    if start != -1 and end != -1 and end > start:
        return t[start:end+1]
    return t.strip()


def _parse_json_safely(txt, schema):
    try:
        cleaned = _clean_json_str(txt)
        d = json.loads(cleaned)
        o = schema.copy()
        if isinstance(d, dict):
            o.update(d)
        return o
    except Exception as e:
        logger.warning(f"Structured JSON parsing fallback: {e}")
        return schema.copy()


def _extract_name_fallback(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines[:5]:
        # Ignore lines with email, URL, phone, or section headers
        if EMAIL_PATTERN.search(line) or LINKEDIN_PATTERN.search(line) or GITHUB_PATTERN.search(line):
            continue
        if re.search(r"(?:resume|curriculum|cv|profile|contact|education|experience)", line, re.I):
            continue
        words = line.split()
        if 1 <= len(words) <= 4 and all(re.match(r"^[A-Za-z.-]+$", w) for w in words):
            return line.title()
    return ""


def _harvest_all_skills(structured, raw_text):
    """
    Multi-Source Skill Harvester: Aggregates skills from explicit lists, project tech stacks,
    experience technologies, certifications, and regex text harvesting.
    """
    master_skills = set()

    # 1. Direct Skill Array Fields
    for field in ["skills", "programming_languages", "frameworks", "databases", "cloud_devops", "ai_ml_skills", "tools_libraries"]:
        val = structured.get(field, [])
        if isinstance(val, list):
            for s in val:
                if s and isinstance(s, str) and s.strip():
                    master_skills.add(s.strip())
        elif isinstance(val, str) and val.strip():
            for s in val.split(","):
                if s.strip():
                    master_skills.add(s.strip())

    # 2. Extract technologies inside Projects array
    projects = structured.get("projects", [])
    if isinstance(projects, list):
        for p in projects:
            if isinstance(p, dict):
                techs = p.get("technologies", [])
                if isinstance(techs, list):
                    for t in techs:
                        if t and isinstance(t, str) and t.strip():
                            master_skills.add(t.strip())
                elif isinstance(techs, str) and techs.strip():
                    for t in techs.split(","):
                        if t.strip():
                            master_skills.add(t.strip())

    # 3. Extract technologies inside Experience array
    exp_list = structured.get("experience_details", [])
    if isinstance(exp_list, list):
        for e in exp_list:
            if isinstance(e, dict):
                techs = e.get("technologies", [])
                if isinstance(techs, list):
                    for t in techs:
                        if t and isinstance(t, str) and t.strip():
                            master_skills.add(t.strip())

    # 4. Regex Skill Harvester from raw text for key industry terms
    key_terms = [
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "SQL", "NoSQL", "MongoDB", "PostgreSQL",
        "MySQL", "Express.js", "Node.js", "React.js", "React", "Angular", "Vue.js", "Docker", "Kubernetes",
        "AWS", "Azure", "GCP", "Linux", "Git", "GitHub", "REST APIs", "GraphQL", "BERT", "FAISS", "Hugging Face",
        "Transformers", "Machine Learning", "Deep Learning", "Natural Language Processing", "NLP",
        "Data Structures", "Algorithms", "Object-Oriented Programming", "Microservices", "System Design", "CI/CD"
    ]
    for term in key_terms:
        if re.search(r"\b" + re.escape(term) + r"\b", raw_text, re.I):
            master_skills.add(term)

    return sorted(list(master_skills))


def _fill_regex_fallbacks(p, t):
    """
    Multi-layer regex fallback filler for candidate metadata.
    """
    p["name"] = p.get("name") or _extract_name_fallback(t)

    m = EMAIL_PATTERN.search(t)
    p["email"] = p.get("email") or (m.group() if m else "")

    m = PHONE_PATTERN.search(t)
    p["phone"] = p.get("phone") or (m.group() if m else "")

    m = LINKEDIN_PATTERN.search(t)
    p["linkedin"] = p.get("linkedin") or (m.group() if m else "")

    m = GITHUB_PATTERN.search(t)
    p["github"] = p.get("github") or (m.group() if m else "")

    if not p.get("cgpa"):
        m_cgpa = CGPA_PATTERN.search(t)
        if m_cgpa:
            p["cgpa"] = m_cgpa.group(1)

    if not p.get("percentage"):
        m_pct = PERCENTAGE_PATTERN.search(t)
        if m_pct:
            p["percentage"] = m_pct.group(1) + "%"

    ys = [int(y) for y in YEAR_PATTERN.findall(t)]
    if ys:
        p["graduation_year"] = p.get("graduation_year") or str(max(ys))

    t_lower = t.lower()
    if not p.get("degree"):
        for d, aliases in DEGREES.items():
            if any(a in t_lower for a in aliases):
                p["degree"] = d
                break

    if not p.get("branch"):
        for b in BRANCHES:
            if b in t_lower:
                p["branch"] = b.title()
                break

    if not p.get("university"):
        for line in t.splitlines()[:15]:
            if any(u in line.lower() for u in KNOWN_UNIVERSITIES):
                p["university"] = line.strip()
                break

    if not p.get("experience"):
        exp_m = re.search(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:experience|exp)", t, re.I)
        if exp_m:
            p["experience"] = exp_m.group(1)
        else:
            p["experience"] = "0.0"

    # Multi-Source Skill Aggregation
    p["skills"] = _harvest_all_skills(p, t)

    return p


def extract_structured_resume(resume_text):
    """
    Extracts deep, commercial-grade structured candidate profile metadata.
    Includes multi-source skill harvesting, detailed projects, academic scores, and verification logging.
    """
    if not resume_text:
        return DEFAULT_RESUME_SCHEMA.copy()
        
    cache_key = hashlib.md5(resume_text.encode('utf-8')).hexdigest()
    if cache_key in _resume_extraction_cache:
        logger.info("Retrieved deep structured resume from cache.")
        return _resume_extraction_cache[cache_key]

    truncated_resume = truncate_text(resume_text, MAX_RESUME_TEXT_LENGTH)

    prompt = f"""You are an expert Resume Parser and Talent Acquisition Analyst.
Perform deep structured extraction of the candidate resume into JSON format.
Return ONLY valid JSON matching this schema:
{{
  "name": "Candidate Full Name",
  "email": "Email address",
  "phone": "Phone number",
  "linkedin": "LinkedIn profile URL or ''",
  "github": "GitHub profile URL or ''",
  "university": "University or College name",
  "degree": "e.g. B.Tech, M.Tech, Bachelor's, Master's, PHD",
  "branch": "Branch of study e.g. Computer Science",
  "cgpa": "CGPA score e.g. 8.22",
  "percentage": "Percentage score e.g. 85%",
  "graduation_year": "Year of graduation e.g. 2027",
  "experience": "Total years of experience e.g. 2.5",
  "skills": ["Master list of all technical and domain skills"],
  "programming_languages": ["Python", "Java", "JavaScript", "SQL"],
  "frameworks": ["Node.js", "Express.js", "React.js", "Spring Boot"],
  "databases": ["MongoDB", "PostgreSQL", "MySQL"],
  "cloud_devops": ["Docker", "Kubernetes", "AWS", "Git"],
  "ai_ml_skills": ["Machine Learning", "BERT", "FAISS", "NLP", "Semantic Search"],
  "soft_skills": ["Leadership", "Communication", "Problem Solving"],
  "projects": [
    {{
      "name": "Project Name",
      "description": "Short project summary",
      "technologies": ["Python", "Node.js", "MongoDB"],
      "role": "Developer/Lead"
    }}
  ],
  "experience_details": [
    {{
      "title": "Job Title",
      "company": "Company Name",
      "duration": "Duration e.g. 6 Months",
      "technologies": ["React", "AWS"]
    }}
  ],
  "certifications": ["List of certifications"],
  "achievements": ["List of achievements and honors"],
  "publications": ["List of research papers or publications"]
}}

Candidate Resume Content:
{truncated_resume}"""

    try:
        content = safe_llm_completion(
            client=client,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=MAX_TOKENS_EXTRACTION_RESUME
        )
        parsed = _parse_json_safely(content, DEFAULT_RESUME_SCHEMA)
        res = _fill_regex_fallbacks(parsed, resume_text)
        
        # Logging for pipeline verification
        logger.info(
            f"Parsed Candidate Profile for '{res.get('name')}': Degree='{res.get('degree')}', "
            f"CGPA='{res.get('cgpa')}', GradYear='{res.get('graduation_year')}', Exp='{res.get('experience')}', "
            f"Skills Count={len(res.get('skills', []))}, Projects Count={len(res.get('projects', []))}"
        )
        
        _resume_extraction_cache[cache_key] = res
        return res
    except Exception as e:
        logger.error(f"Structured resume extraction failed: {e}. Executing full regex fallback harvester.")
        res = _fill_regex_fallbacks(DEFAULT_RESUME_SCHEMA.copy(), resume_text)
        return res


def extract_structured_jd(jd_text):
    """
    Extracts structured requirements from Job Description using safe_llm_completion,
    caching, and regex fallbacks.
    """
    if not jd_text:
        return DEFAULT_JD_SCHEMA.copy()
        
    cache_key = hashlib.md5(jd_text.encode('utf-8')).hexdigest()
    if cache_key in _jd_extraction_cache:
        logger.info("Retrieved structured JD from cache.")
        return _jd_extraction_cache[cache_key]

    truncated_jd = truncate_text(jd_text, MAX_JD_TEXT_LENGTH)

    prompt = f"""Analyze Job Description and extract all skills and eligibility requirements into JSON.
Return ONLY valid JSON matching this schema:
{{
  "required_skills": ["List", "of", "required", "mandatory", "skills"],
  "preferred_skills": ["List", "of", "bonus", "preferred", "skills"],
  "cgpa": "minimum required CGPA e.g. 8.0 or ''",
  "degree": "required degree e.g. Bachelor's, B.Tech or ''",
  "graduation_year": "minimum graduation year e.g. 2026 or ''",
  "experience": "minimum years of experience e.g. 0.0 or ''"
}}

Job Description:
{truncated_jd}"""

    try:
        content = safe_llm_completion(
            client=client,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=MAX_TOKENS_EXTRACTION_JD
        )
        jd = _parse_json_safely(content, DEFAULT_JD_SCHEMA)
        _jd_extraction_cache[cache_key] = jd
    except Exception as e:
        logger.error(f"Structured JD extraction failed: {e}. Using default schema fallback.")
        jd = DEFAULT_JD_SCHEMA.copy()

    text = jd_text.lower()

    if not jd.get("degree"):
        for d, aliases in DEGREES.items():
            if any(a in text for a in aliases):
                jd["degree"] = d
                break

    if not jd.get("graduation_year"):
        m = re.search(r"(?:graduation|grad|batch|passout|year)\s*[:=-]?\s*(?:>=|>|from)?\s*(20\d{2})", text)
        if m:
            jd["graduation_year"] = m.group(1)
        else:
            yrs = YEAR_PATTERN.findall(jd_text)
            if yrs:
                jd["graduation_year"] = yrs[0]

    if not jd.get("cgpa"):
        m = re.search(r"(?:cgpa|gpa|marks?|grade|pointer)\s*[:=-]?\s*(?:>=|>|min|minimum)?\s*(\d+(?:\.\d+)?)", text)
        if m:
            jd["cgpa"] = m.group(1)

    if not jd.get("experience"):
        exp = re.search(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?|yr)", text)
        if exp:
            jd["experience"] = exp.group(1)

    return jd