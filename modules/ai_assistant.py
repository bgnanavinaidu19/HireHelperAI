import hashlib
from openai import OpenAI
from modules.config import (
    logger, 
    OPENROUTER_API_KEY, 
    OPENROUTER_BASE_URL, 
    MAX_TOKENS_ASSISTANT,
    MAX_JD_TEXT_LENGTH,
    truncate_text,
    safe_llm_completion
)

client = OpenAI(
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY,
)

_assistant_cache = {}


def _stringify(items, sep="; "):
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


def ask_recruiter_assistant(question, candidates_list, job_description, chat_history=None):
    """
    Answers recruiter queries about candidate profiles with deep contextual awareness using safe_llm_completion.
    """
    logger.info(f"Answering recruiter question: '{question}'")
    
    if chat_history is None:
        chat_history = []

    cache_key = hashlib.md5(f"{question}:{len(candidates_list)}:{job_description}".encode('utf-8')).hexdigest()
    if cache_key in _assistant_cache:
        logger.info("Retrieved recruiter assistant response from cache.")
        return _assistant_cache[cache_key]

    trunc_jd = truncate_text(job_description, MAX_JD_TEXT_LENGTH)

    candidate_blocks = []
    for idx, c in enumerate(candidates_list[:10]):
        block = (
            f"Candidate Rank #{c.get('Rank', idx+1)}: {c.get('name', c.get('Resume', 'N/A'))}\n"
            f"- Hybrid ATS Score: {c.get('hybrid_score', 0)}%\n"
            f"- Semantic Similarity: {c.get('semantic_score', 0)}%\n"
            f"- Skill Match: {c.get('skill_score', 0)}%\n"
            f"- Requirements Score: {c.get('requirement_score', 0)}%\n"
            f"- Degree & Education: {c.get('degree', 'N/A')} (CGPA: {c.get('cgpa', 'N/A')})\n"
            f"- Experience: {c.get('experience', 'N/A')}\n"
            f"- Matched Skills: {_stringify(c.get('matched_skills', []), ', ') or 'None'}\n"
            f"- Missing Skills: {_stringify(c.get('missing_skills', []), ', ') or 'None'}\n"
            f"- Key Projects: {_stringify(c.get('projects', [])) or 'None'}\n"
            f"- Summary Highlight: {c.get('summary', c.get('Summary', 'N/A'))[:200]}\n"
        )
        candidate_blocks.append(block)

    candidates_context = "\n====================\n".join(candidate_blocks)

    system_message = f"""You are the HireHelper AI Recruiter Assistant, an advanced talent acquisition expert.
Help recruiters analyze, compare, filter, and evaluate candidates objectively against the job description.

TARGET JOB DESCRIPTION:
{trunc_jd}

CANDIDATE POOL DATA:
{candidates_context}

Guidelines:
1. Provide deep, analytical, professional answers referencing candidates specifically by name.
2. Structure your output using Markdown lists, bold text, or Markdown tables where helpful.
3. Compare candidates objectively using evidence from their profile context and ATS scores.
"""

    messages = [{"role": "system", "content": system_message}]
    
    for msg in chat_history[-5:]:
        messages.append({"role": msg["role"], "content": msg["content"]})
        
    messages.append({"role": "user", "content": question})

    try:
        answer = safe_llm_completion(
            client=client,
            messages=messages,
            temperature=0.3,
            max_tokens=MAX_TOKENS_ASSISTANT
        )
        _assistant_cache[cache_key] = answer
        return answer
    except Exception as e:
        logger.error(f"Recruiter assistant response generation failed: {e}.")
        return "⚠️ Error: Failed to generate response from AI Recruiter Assistant. Please check system logs."
