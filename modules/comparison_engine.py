import hashlib
from openai import OpenAI
from modules.config import (
    logger, 
    OPENROUTER_API_KEY, 
    OPENROUTER_BASE_URL, 
    MAX_TOKENS_COMPARISON,
    MAX_JD_TEXT_LENGTH,
    truncate_text,
    safe_llm_completion
)

client = OpenAI(
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY,
)

_comparison_cache = {}


def _stringify_list(items, sep="; "):
    if not items:
        return ""
    res = []
    for item in items:
        if isinstance(item, dict):
            val = item.get("title") or item.get("name") or item.get("description") or str(item)
            res.append(str(val))
        else:
            res.append(str(item))
    return sep.join(res)


def compare_candidates_structured(cand_a, cand_b):
    """
    Prepares a clean comparative data structure for Candidate A and Candidate B.
    """
    logger.info(f"Comparing candidates structured: {cand_a.get('name')} vs {cand_b.get('name')}")
    
    proj_a = _stringify_list(cand_a.get("projects", []))
    if len(proj_a) > 200:
        proj_a = proj_a[:197] + "..."
        
    proj_b = _stringify_list(cand_b.get("projects", []))
    if len(proj_b) > 200:
        proj_b = proj_b[:197] + "..."

    comparison = {
        "Attribute": [
            "Name",
            "Overall Hybrid Match Score",
            "Semantic Similarity Score",
            "Required Skills Score",
            "Hard Requirements Validation Score",
            "Work Experience",
            "Degree / Qualification",
            "CGPA / GPA",
            "Matched Required Skills",
            "Missing Required Skills",
            "Key Projects & Highlights"
        ],
        cand_a.get("name", "Candidate A"): [
            cand_a.get("name", "Candidate A"),
            f"{cand_a.get('hybrid_score', 0)}%",
            f"{cand_a.get('semantic_score', 0)}%",
            f"{cand_a.get('skill_score', 0)}%",
            f"{cand_a.get('requirement_score', 0)}%",
            cand_a.get("experience", "N/A"),
            cand_a.get("degree", "N/A"),
            cand_a.get("cgpa", "N/A"),
            _stringify_list(cand_a.get("matched_skills", []), ", ") or "None",
            _stringify_list(cand_a.get("missing_skills", []), ", ") or "None",
            proj_a or "None"
        ],
        cand_b.get("name", "Candidate B"): [
            cand_b.get("name", "Candidate B"),
            f"{cand_b.get('hybrid_score', 0)}%",
            f"{cand_b.get('semantic_score', 0)}%",
            f"{cand_b.get('skill_score', 0)}%",
            f"{cand_b.get('requirement_score', 0)}%",
            cand_b.get("experience", "N/A"),
            cand_b.get("degree", "N/A"),
            cand_b.get("cgpa", "N/A"),
            _stringify_list(cand_b.get("matched_skills", []), ", ") or "None",
            _stringify_list(cand_b.get("missing_skills", []), ", ") or "None",
            proj_b or "None"
        ]
    }
    return comparison


def generate_comparison_recommendation(cand_a, cand_b, job_description):
    """
    Generates an in-depth comparative HR evaluation using safe_llm_completion.
    """
    cand_a_name = cand_a.get('name', 'Candidate A')
    cand_b_name = cand_b.get('name', 'Candidate B')
    
    cache_key = hashlib.md5(f"{cand_a_name}:{cand_b_name}:{job_description}".encode('utf-8')).hexdigest()
    if cache_key in _comparison_cache:
        logger.info("Retrieved comparison recommendation from cache.")
        return _comparison_cache[cache_key]

    trunc_jd = truncate_text(job_description, MAX_JD_TEXT_LENGTH)

    prompt = f"""You are an HR Director. Provide a DEEP comparative analysis between two candidates for the target role.

Target Job Description:
{trunc_jd}

--------------------
CANDIDATE A: {cand_a_name}
- Hybrid Match Score: {cand_a.get('hybrid_score', 0)}%
- Semantic Match: {cand_a.get('semantic_score', 0)}% | Skill Match: {cand_a.get('skill_score', 0)}% | Requirements Match: {cand_a.get('requirement_score', 0)}%
- Education: {cand_a.get('degree', 'N/A')} (CGPA: {cand_a.get('cgpa', 'N/A')}) | Experience: {cand_a.get('experience', 'N/A')}
- Matched Skills: {_stringify_list(cand_a.get('matched_skills', []), ', ')}
- Missing Skills: {_stringify_list(cand_a.get('missing_skills', []), ', ')}
- Projects: {_stringify_list(cand_a.get('projects', []))}

--------------------
CANDIDATE B: {cand_b_name}
- Hybrid Match Score: {cand_b.get('hybrid_score', 0)}%
- Semantic Match: {cand_b.get('semantic_score', 0)}% | Skill Match: {cand_b.get('skill_score', 0)}% | Requirements Match: {cand_b.get('requirement_score', 0)}%
- Education: {cand_b.get('degree', 'N/A')} (CGPA: {cand_b.get('cgpa', 'N/A')}) | Experience: {cand_b.get('experience', 'N/A')}
- Matched Skills: {_stringify_list(cand_b.get('matched_skills', []), ', ')}
- Missing Skills: {_stringify_list(cand_b.get('missing_skills', []), ', ')}
- Projects: {_stringify_list(cand_b.get('projects', []))}

Provide a deep, professional comparison in Markdown format:

### 1. 📊 Side-by-Side Architectural & Skill Evaluation
(Analyze technical depth, domain expertise, and practical execution capability of each candidate)

### 2. ⚖️ Strengths & Key Trade-offs
- **{cand_a_name}**: (Key advantages vs trade-offs)
- **{cand_b_name}**: (Key advantages vs trade-offs)

### 3. 🏆 Final Hiring Recommendation
(Clear recommendation on which candidate is more suitable, why, and in what context)
"""

    try:
        content = safe_llm_completion(
            client=client,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=MAX_TOKENS_COMPARISON
        )
        _comparison_cache[cache_key] = content
        return content
    except Exception as e:
        logger.error(f"Comparison recommendation failed: {e}.")
        higher_cand = cand_a_name if cand_a.get('hybrid_score', 0) >= cand_b.get('hybrid_score', 0) else cand_b_name
        fallback_text = (
            f"### 1. 📊 Side-by-Side Evaluation\n"
            f"- **{cand_a_name}**: Hybrid Score {cand_a.get('hybrid_score', 0)}% (Skills: {cand_a.get('skill_score', 0)}%)\n"
            f"- **{cand_b_name}**: Hybrid Score {cand_b.get('hybrid_score', 0)}% (Skills: {cand_b.get('skill_score', 0)}%)\n\n"
            f"### 3. 🏆 Final Hiring Recommendation\n"
            f"Based on hybrid scoring rules, **{higher_cand}** holds the higher overall match rating."
        )
        _comparison_cache[cache_key] = fallback_text
        return fallback_text
