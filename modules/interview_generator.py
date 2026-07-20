from openai import OpenAI
from modules.config import logger, OPENROUTER_API_KEY, OPENROUTER_BASE_URL, LLM_MODEL

# Instantiate OpenRouter client
client = OpenAI(
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY,
)


def generate_interview_questions(resume_text, job_description):
    """
    Generates tailored interview questions in four categories based on candidate resume and JD.
    """
    logger.info("Generating customized interview questions.")
    
    prompt = f"""You are an expert technical interviewer and talent acquisition specialist.
Generate a structured list of interview questions tailored for the candidate based on their resume and the target job description.

Generate questions across 4 categories:
1. **Technical Questions**: Depth checks on skills mentioned in the resume that match the job description requirements.
2. **Behavioral Questions**: Collaboration, leadership, problem-solving, and adaptability.
3. **Project-based Questions**: Deep-dive questions on specific projects listed in their resume.
4. **Coding / Scenario Challenges**: A practical challenge or system design scenario suited for the candidate's level.

Format your output in clean Markdown using headings (###) for each category.

Resume:
{resume_text}

Job Description:
{job_description}
"""

    try:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3
        )
        content = response.choices[0].message.content.strip()
        logger.info("Interview questions generated successfully.")
        return content
    except Exception as e:
        logger.error(f"Error generating interview questions: {e}")
        return "### ⚠️ Error\nFailed to generate interview questions. Please try again."
