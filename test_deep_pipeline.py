import json
from modules.resume_parser import extract_text_from_pdf
from modules.structured_extractor import extract_structured_resume, extract_structured_jd
from modules.skill_matcher import match_skills_advanced
from modules.summary_generator import generate_resume_summary
from modules.interview_generator import generate_interview_questions

print("==================================================")
print("Testing Commercial ATS Pipeline End-to-End")
print("==================================================")

sample_resume_pdf = "resumes/resume1.pdf"

print(f"\n1. Testing Text Extraction & Cleaning for '{sample_resume_pdf}'...")
text = extract_text_from_pdf(sample_resume_pdf)
print(f"Extracted Text Length: {len(text)} characters")
print("First 300 characters of cleaned text:")
print(text[:300])

print("\n2. Testing Commercial Structured Candidate Extraction...")
structured = extract_structured_resume(text)

print("\n--- EXTRACTED CANDIDATE JSON STRUCTURE ---")
print(json.dumps({
    "Name": structured.get("name"),
    "Email": structured.get("email"),
    "Phone": structured.get("phone"),
    "LinkedIn": structured.get("linkedin"),
    "GitHub": structured.get("github"),
    "University": structured.get("university"),
    "Degree": structured.get("degree"),
    "Branch": structured.get("branch"),
    "CGPA": structured.get("cgpa"),
    "Graduation Year": structured.get("graduation_year"),
    "Experience (Years)": structured.get("experience"),
    "Total Harvested Skills Count": len(structured.get("skills", [])),
    "Harvested Skills Sample": structured.get("skills", [])[:10],
    "Projects Count": len(structured.get("projects", [])),
    "Projects Sample": structured.get("projects", [])[:2]
}, indent=2))

sample_jd = """
Software Development Engineer Intern
Requirements: B.Tech in Computer Science, Minimum CGPA 8.0/10, Graduation Year 2026/2027.
Required Skills: Python, Java, JavaScript, SQL, Node.js, Express.js, React.js, MongoDB, REST APIs, Git, Docker, Linux, Data Structures & Algorithms.
Preferred Skills: Machine Learning, NLP, BERT, FAISS, Semantic Search, Kubernetes, AWS.
"""

print("\n3. Testing Job Description Extraction & Skill Matcher...")
structured_jd = extract_structured_jd(sample_jd)
req_skills = structured_jd.get("required_skills", [])
pref_skills = structured_jd.get("preferred_skills", [])

skill_res = match_skills_advanced(structured.get("skills", []), req_skills, pref_skills)
print(f"Matched Required Skills ({len(skill_res['matched_required'])}/{len(req_skills)}): {skill_res['matched_required']}")
print(f"Missing Required Skills ({len(skill_res['missing_required'])}/{len(req_skills)}): {skill_res['missing_required']}")

print("\n4. Testing Executive Candidate Summary Generator...")
summary = generate_resume_summary(text, sample_jd, structured_resume=structured, skill_res=skill_res)
print("\n--- EXECUTIVE SUMMARY OUTPUT ---")
print(summary[:600] + "\n...")

print("\n5. Testing Tailored Project-Driven Interview Questions Generator...")
questions = generate_interview_questions(text, sample_jd, structured_resume=structured)
print("\n--- INTERVIEW QUESTIONS OUTPUT ---")
print(questions[:600] + "\n...")

print("\n==================================================")
print("✅ Commercial ATS Pipeline Verification Completed!")
print("==================================================")
