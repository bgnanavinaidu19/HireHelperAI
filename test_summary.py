from modules.resume_parser import extract_text_from_pdf
from modules.summary_generator import generate_resume_summary

resume = extract_text_from_pdf("resumes/resume1.pdf")

job_description = """
Looking for a Python Developer with knowledge of
Python,
Machine Learning,
SQL,
Git,
REST APIs,
Data Structures.
"""

summary = generate_resume_summary(resume, job_description)

print(summary)