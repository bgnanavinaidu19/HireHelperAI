import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
)


def generate_resume_summary(resume_text, job_description):

    prompt = f"""
You are an experienced HR Recruiter.

Analyze the candidate's resume against the job description.

Resume:
{resume_text}

Job Description:
{job_description}

Return the response in Markdown using exactly these headings:

# Professional Summary

(4-5 lines)

# Strengths

- Bullet points

# Missing Skills

- Bullet points

# Overall Recommendation

One short paragraph.

Be concise, professional, and compare the resume only against the given job description.
"""

    response = client.chat.completions.create(
        model="openrouter/auto",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.3,
    )

    return response.choices[0].message.content