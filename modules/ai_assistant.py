from openai import OpenAI
from modules.config import logger, OPENROUTER_API_KEY, OPENROUTER_BASE_URL, LLM_MODEL

# Instantiate OpenRouter client
client = OpenAI(
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY,
)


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
    Answers recruiter queries about candidate profiles.
    """
    logger.info(f"Answering recruiter question: '{question}'")
    
    if chat_history is None:
        chat_history = []

    # Compile candidate context details
    candidate_blocks = []
    for idx, c in enumerate(candidates_list):
        block = (
            f"Candidate Rank #{c.get('Rank', idx+1)}: {c.get('name', c.get('Resume', 'N/A'))}\n"
            f"- Hybrid Score: {c.get('hybrid_score', c.get('Similarity Score', 0))}%\n"
            f"- Semantic Similarity: {c.get('semantic_score', c.get('Similarity Score', 0))}%\n"
            f"- Skill Match: {c.get('skill_score', 0)}%\n"
            f"- Requirements Score: {c.get('requirement_score', 0)}%\n"
            f"- Education: {c.get('degree', 'N/A')} (CGPA: {c.get('cgpa', 'N/A')})\n"
            f"- Experience: {c.get('experience', 'N/A')}\n"
            f"- Matched Skills: {_stringify(c.get('matched_skills', []), ', ') or 'None'}\n"
            f"- Missing Skills: {_stringify(c.get('missing_skills', []), ', ') or 'None'}\n"
            f"- Projects: {_stringify(c.get('projects', [])) or 'None'}\n"
            f"- Summary: {c.get('summary', c.get('Summary', 'N/A'))}\n"
        )
        candidate_blocks.append(block)

    candidates_context = "\n====================\n".join(candidate_blocks)

    system_message = f"""You are the HireHelper AI Recruiter Assistant, an advanced talent acquisition chatbot.
Your role is to help recruiters analyze, filter, and compare candidate profiles against the job description.

JOB DESCRIPTION:
{job_description}

CANDIDATE POOL INFORMATION:
{candidates_context}

Guidelines:
1. Answer the recruiter's questions objectively, referencing specific candidates by name.
2. Rely only on the candidate pool info and job description. Do not make up facts.
3. Keep answers professional, analytical, and structured (use lists, bold text, or markdown tables when helpful).
4. If the question cannot be answered from the details, mention that details are unavailable.
"""

    messages = [{"role": "system", "content": system_message}]
    
    # Append chat history (limit to last 10 messages to save token usage)
    for msg in chat_history[-10:]:
        messages.append({"role": msg["role"], "content": msg["content"]})
        
    # Append current question
    messages.append({"role": "user", "content": question})

    try:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=0.3
        )
        answer = response.choices[0].message.content.strip()
        logger.info("AI Recruiter Assistant answered successfully.")
        return answer
    except Exception as e:
        logger.error(f"Error in AI Recruiter Assistant chat: {e}")
        return "⚠️ Error: Failed to generate a response from the AI assistant. Please check connection and try again."
