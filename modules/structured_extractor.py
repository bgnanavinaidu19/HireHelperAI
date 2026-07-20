import json
import re
from openai import OpenAI
from modules.config import logger, OPENROUTER_API_KEY, OPENROUTER_BASE_URL, LLM_MODEL

client = OpenAI(base_url=OPENROUTER_BASE_URL, api_key=OPENROUTER_API_KEY)

DEFAULT_RESUME_SCHEMA = {
    "name": "",
    "email": "",
    "phone": "",
    "college": "",
    "education": [],
    "degree": "",
    "branch": "",
    "cgpa": "",
    "graduation_year": "",
    "experience": "",
    "skills": [],
    "projects": [],
    "certifications": [],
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

EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_PATTERN = re.compile(r"(?:\+91[\s-]?)?[6-9]\d{9}")
CGPA_PATTERN = re.compile(r"(?:cgpa|gpa|grade\s*point\s*average|cumulative\s*grade\s*point\s*average|pointer)\s*[:=/\-–—]?\s*(?:of)?\s*(\d+(?:\.\d{1,2})?)", re.I)
YEAR_PATTERN = re.compile(r"\b20\d{2}\b")
DEGREES = {
    "B.Tech": ["b.tech", "btech", "bachelor of technology", "bachelor", "bachelors", "be", "b.e.", "bs", "b.s."],
    "M.Tech": ["m.tech", "mtech", "master of technology", "master", "masters", "me", "m.e.", "ms", "m.s.", "mca"],
    "PhD": ["phd", "doctorate", "doctor"]
}
BRANCHES = [
    "computer science and engineering", "computer science", "information technology",
    "artificial intelligence", "data science", "electronics and communication",
    "electrical engineering", "mechanical engineering", "civil engineering", "cyber security"
]


def _clean(t):
    if not t:
        return ""
    # Try finding backtick block
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m:
        return m.group(1).strip()
    # Try finding outer JSON braces
    start = t.find('{')
    end = t.rfind('}')
    if start != -1 and end != -1 and end > start:
        return t[start:end+1]
    return t.strip()


def _parse(txt, schema):
    try:
        cleaned = _clean(txt)
        d = json.loads(cleaned)
        o = schema.copy()
        if isinstance(d, dict):
            o.update(d)
        return o
    except Exception as e:
        logger.warning(f"JSON parse fallback triggered: {e}")
        return schema.copy()


def _deg(t):
    t = t.lower()
    for d, v in DEGREES.items():
        if any(x in t for x in v):
            return d
    return ""


def _branch(t):
    t = t.lower()
    for b in BRANCHES:
        if b in t:
            return b.title()
    return ""


def _fill(p, t):
    m = EMAIL_PATTERN.search(t)
    p["email"] = p["email"] or (m.group() if m else "")
    m = PHONE_PATTERN.search(t)
    p["phone"] = p["phone"] or (m.group() if m else "")
    
    # CGPA fallback
    if not p.get("cgpa"):
        m_cgpa = CGPA_PATTERN.search(t)
        if m_cgpa:
            p["cgpa"] = m_cgpa.group(1)
            
    ys = [int(y) for y in YEAR_PATTERN.findall(t)]
    p["graduation_year"] = p["graduation_year"] or (str(max(ys)) if ys else "")
    p["degree"] = p["degree"] or _deg(t)
    p["branch"] = p["branch"] or _branch(t)
    
    # Experience fallback
    if not p.get("experience"):
        exp_m = re.search(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:experience|exp)", t, re.I)
        if exp_m:
            p["experience"] = exp_m.group(1)
            
    return p


def extract_structured_resume(resume_text):
    prompt = f"""Extract structured information from the resume into JSON format.
Return ONLY valid JSON matching this schema structure:
{{
  "name": "Full Name",
  "email": "email@example.com",
  "phone": "phone number",
  "degree": "e.g. B.Tech, Master's, PHD",
  "cgpa": "CGPA / GPA score e.g. 8.5",
  "graduation_year": "Year of graduation e.g. 2022",
  "experience": "Total years of experience e.g. 3",
  "skills": ["skill1", "skill2"],
  "projects": ["project1", "project2"],
  "education": ["education details"],
  "certifications": ["cert1"]
}}
Resume Content:
{resume_text}"""
    try:
        r = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0
        )
        return _fill(_parse(r.choices[0].message.content, DEFAULT_RESUME_SCHEMA), resume_text)
    except Exception as e:
        logger.exception(f"Resume extraction failed: {e}")
        return _fill(DEFAULT_RESUME_SCHEMA.copy(), resume_text)


def extract_structured_jd(jd_text):
    prompt = f"""Analyze the Job Description and extract all skills and explicit eligibility requirements.
Return ONLY valid JSON with this schema:
{{
  "required_skills": ["list", "of", "required", "skills"],
  "preferred_skills": ["list", "of", "bonus", "or", "preferred", "skills"],
  "cgpa": "minimum required CGPA number if mentioned, e.g. 7.5 (leave empty string '' if not mentioned)",
  "degree": "required degree if mentioned e.g. Bachelor's, B.Tech, Master's (leave empty string '' if not mentioned)",
  "graduation_year": "minimum graduation year if mentioned e.g. 2020 (leave empty string '' if not mentioned)",
  "experience": "minimum years of experience required if mentioned e.g. 2 (leave empty string '' if not mentioned)"
}}

Job Description:
{jd_text}"""

    try:
        r = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0
        )

        jd = _parse(r.choices[0].message.content, DEFAULT_JD_SCHEMA)
        text = jd_text.lower()

        # Degree fallback
        if not jd.get("degree"):
            jd["degree"] = _deg(text)

        # Graduation year fallback
        if not jd.get("graduation_year"):
            m = re.search(r"(?:graduation|grad|batch|passout|year)\s*[:=-]?\s*(?:>=|>|from)?\s*(20\d{2})", text)
            if m:
                jd["graduation_year"] = m.group(1)
            else:
                yrs = YEAR_PATTERN.findall(jd_text)
                if yrs:
                    jd["graduation_year"] = yrs[0]

        # CGPA fallback
        if not jd.get("cgpa"):
            m = re.search(r"(?:cgpa|gpa|marks?|grade|pointer)\s*[:=-]?\s*(?:>=|>|min|minimum)?\s*(\d+(?:\.\d+)?)", text)
            if m:
                jd["cgpa"] = m.group(1)

        # Experience fallback
        if not jd.get("experience"):
            exp = re.search(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?|yr)", text)
            if exp:
                jd["experience"] = exp.group(1)
            else:
                exp2 = re.search(r"(?:exp|experience)\s*[:=-]?\s*(\d+(?:\.\d+)?)", text)
                if exp2:
                    jd["experience"] = exp2.group(1)

        return jd

    except Exception:
        logger.exception("JD extraction failed")
        return DEFAULT_JD_SCHEMA.copy()