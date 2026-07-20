from openai import OpenAI
from modules.config import logger, OPENROUTER_API_KEY, OPENROUTER_BASE_URL, LLM_MODEL

# Instantiate OpenRouter client
client = OpenAI(
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY,
)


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
    if len(proj_a) > 150:
        proj_a = proj_a[:147] + "..."
        
    proj_b = _stringify_list(cand_b.get("projects", []))
    if len(proj_b) > 150:
        proj_b = proj_b[:147] + "..."

    comparison = {
        "Attribute": [
            "Name",
            "Overall Hybrid Score",
            "Semantic Similarity",
            "Skill Match Score",
            "Requirements Validation Score",
            "Experience",
            "Degree / Education",
            "CGPA",
            "Matched Skills",
            "Missing Skills",
            "Key Projects"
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
    Uses LLM to write a comparative evaluation between Candidate A and Candidate B.
    """
    logger.info("Generating LLM comparison recommendation.")
    
    prompt = f"""You are a professional HR Director and recruiter.
Analyze and compare the following two candidates who have applied for the role.
Provide a side-by-side assessment, highlight key differences, and give a recommendation on who is the better fit and in what contexts.

Job Description:
{job_description}

--------------------
CANDIDATE A:
- Name: {cand_a.get('name', 'Candidate A')}
- Hybrid Match Score: {cand_a.get('hybrid_score', 0)}%
- Semantic Match: {cand_a.get('semantic_score', 0)}%
- Skill Match: {cand_a.get('skill_score', 0)}%
- Requirements Match: {cand_a.get('requirement_score', 0)}%
- Experience: {cand_a.get('experience', 'N/A')}
- Education: {cand_a.get('degree', 'N/A')} (CGPA: {cand_a.get('cgpa', 'N/A')})
- Skills List: {_stringify_list(cand_a.get('skills', []), ', ')}
- Key Projects: {_stringify_list(cand_a.get('projects', []))}

--------------------
CANDIDATE B:
- Name: {cand_b.get('name', 'Candidate B')}
- Hybrid Match Score: {cand_b.get('hybrid_score', 0)}%
- Semantic Match: {cand_b.get('semantic_score', 0)}%
- Skill Match: {cand_b.get('skill_score', 0)}%
- Requirements Match: {cand_b.get('requirement_score', 0)}%
- Experience: {cand_b.get('experience', 'N/A')}
- Education: {cand_b.get('degree', 'N/A')} (CGPA: {cand_b.get('cgpa', 'N/A')})
- Skills List: {_stringify_list(cand_b.get('skills', []), ', ')}
- Key Projects: {_stringify_list(cand_b.get('projects', []))}

Provide a detailed comparison in Markdown format:
1. ### Side-by-Side Analysis
2. ### Strengths & Trade-offs (For each candidate)
3. ### Final Recommendation (Which candidate is more suitable and why)
"""

    try:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3
        )
        content = response.choices[0].message.content.strip()
        logger.info("LLM comparison recommendation generated successfully.")
        return content
    except Exception as e:
        logger.error(f"Error generating comparison recommendation: {e}")
        return "### ⚠️ Error\nFailed to generate comparative recommendation. Please try again."
