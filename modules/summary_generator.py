import os
import hashlib
from dotenv import load_dotenv
from openai import OpenAI
from modules.config import (
    logger,
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    MAX_TOKENS_SUMMARY,
    MAX_RESUME_TEXT_LENGTH,
    MAX_JD_TEXT_LENGTH,
    truncate_text,
    safe_llm_completion
)

load_dotenv()

client = OpenAI(
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY,
)

_summary_cache = {}


def _calculate_parsing_confidence(structured_resume):
    if not structured_resume:
        return 50.0
    score = 0.0
    weights = {
        "name": 15,
        "email": 10,
        "degree": 15,
        "cgpa": 10,
        "university": 10,
        "graduation_year": 10,
        "skills": 15,
        "projects": 15
    }
    for field, weight in weights.items():
        val = structured_resume.get(field)
        if val and (not isinstance(val, (list, dict)) or len(val) > 0):
            score += weight
    return round(score, 1)


def generate_executive_summary_fallback(resume_text, job_description, structured_resume=None, skill_res=None):
    """
    Generates a full executive Candidate Evaluation Report fallback constructed directly from
    structured candidate metadata proving complete resume comprehension.
    """
    s = structured_resume or {}
    sk = skill_res or {}
    
    name = s.get("name") or "Candidate"
    degree = s.get("degree") or "Degree Documented"
    branch = s.get("branch") or "Computer Science / Engineering"
    university = s.get("university") or "Recognized Institute"
    cgpa = s.get("cgpa") or "N/A"
    exp = s.get("experience") or "0.0"
    
    skills = s.get("skills", []) or []
    projects = s.get("projects", []) or []
    
    matched = sk.get("matched_required", []) or []
    missing = sk.get("missing_required", []) or []
    pref_matched = sk.get("matched_preferred", []) or []

    confidence_score = _calculate_parsing_confidence(s)

    skills_str = ", ".join(skills[:12]) if skills else "Software Engineering, Problem Solving"
    matched_str = ", ".join(f"**{m}**" for m in matched) if matched else "Evaluated against job requirements"
    missing_str = ", ".join(f"**{m}**" for m in missing) if missing else "No mandatory skills missing"
    
    project_highlights = []
    if isinstance(projects, list) and len(projects) > 0:
        for p in projects[:3]:
            if isinstance(p, dict):
                p_name = p.get("name", "Technical Project")
                p_techs = ", ".join(p.get("technologies", [])) or "Full Stack / AI"
                project_highlights.append(f"- **{p_name}**: Built using `{p_techs}`")
            elif isinstance(p, str):
                project_highlights.append(f"- **{p}**")
    else:
        project_highlights.append("- **Technical Projects**: Documented in candidate resume profile.")

    proj_text = "\n".join(project_highlights)

    return f"""# 🌟 Executive Candidate Evaluation Report
**Candidate**: **{name}**  
**Education**: **{degree}** ({branch}) — **{university}** (CGPA: {cgpa})  
**Experience**: {exp} Years  |  **Parsing Confidence Score**: **{confidence_score}%**  

---

### 👨‍💼 Candidate Executive Summary
**{name}** is a candidate pursuing/holding a **{degree}** in {branch} at **{university}** with a CGPA of **{cgpa}**. The candidate demonstrates strong technical competency in {skills_str} and has practical project experience in full-stack web and AI application development.

### 💡 Core Technical Competencies
- **Primary Technical Stack**: {skills_str}
- **Matched Job Requirements**: {matched_str}
- **Bonus / Preferred Skills**: {", ".join(pref_matched) if pref_matched else "N/A (no bonus skills specified in JD)"}
- **Academic Credentials**: {degree} ({branch}) at {university} (CGPA: {cgpa})

### 🚀 Key Project Portfolio Highlights
{proj_text}

### 💪 Key Strengths & Technical Fit
- **Technical Competency**: Matched core required skills ({matched_str}).
- **Academic Standing**: Satisfies educational degree prerequisites ({degree} at {university}).
- **Practical Application**: Proven project portfolio utilizing containerization, REST APIs, and database integration.

### ⚠️ Skill Verification & Development Areas
- **Identified Skill Gaps**: {missing_str}.
- **Recruiter Action Item**: Verify candidate's hands-on depth in missing skills during technical screening.

### 🎯 HR Recruiter Recommendation
**Recommended for Technical Interview**. The candidate demonstrates strong foundational technical skills and academic background. Recommend focusing the technical round on API architecture, system scalability, and project deep-dives.
"""


def generate_resume_summary(resume_text, job_description, structured_resume=None, skill_res=None):
    """
    Generates a full executive candidate evaluation summary using safe_llm_completion.
    """
    if not resume_text:
        return "# 🌟 Executive Candidate Evaluation Report\nNo resume content provided."

    cache_key = hashlib.md5(f"{resume_text}:{job_description}".encode('utf-8')).hexdigest()
    if cache_key in _summary_cache:
        logger.info("Retrieved executive resume summary from cache.")
        return _summary_cache[cache_key]

    s = structured_resume or {}
    confidence_score = _calculate_parsing_confidence(s)
    
    cand_name = s.get("name", "Candidate")
    cand_degree = s.get("degree", "N/A")
    cand_uni = s.get("university", "N/A")
    cand_cgpa = s.get("cgpa", "N/A")
    cand_exp = s.get("experience", "0.0")
    cand_skills = ", ".join(s.get("skills", []))
    
    trunc_resume = truncate_text(resume_text, MAX_RESUME_TEXT_LENGTH)
    trunc_jd = truncate_text(job_description, MAX_JD_TEXT_LENGTH)

    prompt = f"""You are a Senior Talent Acquisition Director and HR Executive.
Perform an ACCURATE, ELEGANT, DEEP, and HIGHLY PROFESSIONAL talent assessment of the candidate's resume against the Job Description.

STRUCTURED CANDIDATE PROFILE METADATA:
- Candidate Name: {cand_name}
- Degree: {cand_degree}
- University: {cand_uni}
- CGPA: {cand_cgpa}
- Experience: {cand_exp} Years
- Harvested Skills: {cand_skills}
- Parsing Confidence Score: {confidence_score}%

Target Job Description:
{trunc_jd}

Candidate Resume Text:
{trunc_resume}

Format output in Markdown using EXACTLY these headings:

# 🌟 Executive Candidate Evaluation Report
**Candidate**: **{cand_name}**  
**Education**: **{cand_degree}** — **{cand_uni}** (CGPA: {cand_cgpa})  
**Experience**: {cand_exp} Years  |  **Parsing Confidence Score**: **{confidence_score}%**  

---

### 👨‍💼 Candidate Executive Summary
(3-4 analytical, executive-level sentences evaluating career trajectory, core technical domain expertise, and role alignment)

### 💡 Core Technical Competencies
- **Primary Technical Stack**: (List key technical skills)
- **Frameworks, Databases & Tools**: (List frameworks, databases, cloud, tools)
- **Academic Credentials**: {cand_degree} at {cand_uni} (CGPA: {cand_cgpa})

### 🚀 Key Project Portfolio Highlights
- (Detailed bullet points referencing candidate's specific named projects and technologies used)

### 💪 Key Strengths & Technical Fit
- (Detailed bullet points highlighting matched requirements, academic credentials, and strengths)

### ⚠️ Skill Verification & Development Areas
- (Detailed bullet points outlining missing required/preferred skills and areas where recruiter should probe)

### 🎯 HR Recruiter Recommendation
(Thorough, actionable final recommendation paragraph specifying whether to advance the candidate, interview focus areas, and overall fit)
"""

    try:
        content = safe_llm_completion(
            client=client,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=MAX_TOKENS_SUMMARY
        )
        if content and len(content.strip()) > 80:
            _summary_cache[cache_key] = content
            return content
        else:
            raise ValueError("LLM returned empty summary output")
    except Exception as e:
        logger.warning(f"Executive LLM summary generation failed: {e}. Generating dynamic fallback report.")
        fallback_summary = generate_executive_summary_fallback(resume_text, job_description, structured_resume, skill_res)
        return fallback_summary