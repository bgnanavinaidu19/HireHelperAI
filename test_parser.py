import os
import json
from modules.pipeline import analyze_candidates

# Define test job description with specific structured requirements
job_description = """
Job Title: Senior Python & Backend Developer

Required Skills:
- Python
- Spring Boot
- REST APIs
- SQL
- AWS
- Git
- Docker

Preferred Skills:
- Kubernetes
- Linux
- Node.js

Requirements:
- Degree: Bachelor's
- CGPA: >= 7.5
- Experience: 2+ years
- Graduation Year: >= 2020
"""

# Gather local test resumes
resume_folder = "resumes"
resume_paths = []
for file in os.listdir(resume_folder):
    if file.endswith(".pdf"):
        resume_paths.append(os.path.join(resume_folder, file))

if not resume_paths:
    print("❌ No resumes found in 'resumes/' folder. Please add resume PDFs first.")
    exit(1)

print(f"🔍 Found {len(resume_paths)} test resume(s): {resume_paths}")
print("🚀 Starting analysis using new Hybrid ATS Pipeline...\n")

# Run analysis
results = analyze_candidates(job_description, resume_paths)

print("\n" + "="*80)
print("🏆 HYBRID ATS PIPELINE RESULTS")
print("="*80 + "\n")

for cand in results:
    print(f"Rank #{cand['Rank']}: {cand['name']}")
    print(f"📄 File: {cand['Resume']}")
    print(f"📧 Email: {cand['email']} | 📞 Phone: {cand['phone']}")
    print(f"⭐ Match Level: {cand['Match Level']}")
    print(f"📊 Scores Breakdown:")
    print(f"   - Overall Hybrid Score:    {cand['hybrid_score']}%")
    print(f"   - Semantic Similarity:     {cand['semantic_score']}%")
    print(f"   - Skill Match Score:       {cand['skill_score']}%")
    print(f"   - Requirement Match Score: {cand['requirement_score']}%")
    print(f"   - Bonus Skills Score:      {cand['bonus_score']}%")
    print()
    
    print("✅ Matched Required Skills:")
    print(f"   {', '.join(cand['matched_skills']) if cand['matched_skills'] else 'None'}")
    print("❌ Missing Required Skills:")
    print(f"   {', '.join(cand['missing_skills']) if cand['missing_skills'] else 'None'}")
    
    print("\n📝 Requirement Validation Checks:")
    for req_name, check in cand['requirement_checks'].items():
        status_icon = "🟢 PASS" if check['status'] == "PASS" else ("🔴 FAIL" if check['status'] == "FAIL" else "⚪ N/A")
        print(f"   - {req_name.upper():<16}: {status_icon:<7} ({check['details']})")
        
    print("\n💡 Sample Interview Questions:")
    # Print first few lines of generated questions
    q_lines = cand['interview_questions'].split("\n")
    for line in q_lines[:8]:
        print(f"   {line}")
    print("   ...")
    print("-" * 80 + "\n")

print("✅ Integration test completed successfully. Check 'app.log' for detailed step-by-step logs.")