from modules.summary_generator import generate_resume_summary
from modules.skill_matcher import extract_required_skills, match_skills
from modules.resume_parser import extract_text_from_pdf
from modules.embeddings import generate_embedding
from modules.faiss_index import create_faiss_index
from modules.candidate_ranker import rank_candidates

import os
import faiss
import numpy as np

# -------------------------------
# Folder containing resumes
# -------------------------------
resume_folder = "resumes"

resume_texts = []
embeddings = []
resume_names = []

# -------------------------------
# Read all PDF resumes
# -------------------------------
for file in os.listdir(resume_folder):
    if file.endswith(".pdf"):
        pdf_path = os.path.join(resume_folder, file)

        text = extract_text_from_pdf(pdf_path)
        embedding = generate_embedding(text)

        resume_texts.append(text)
        embeddings.append(embedding)
        resume_names.append(file)

# -------------------------------
# Create FAISS Index
# -------------------------------
index = create_faiss_index(embeddings)

print("✅ FAISS Index Created Successfully!")
print("Number of resumes indexed:", index.ntotal)

# -------------------------------
# Job Description
# -------------------------------
job_description = """
Job Title: Java Backend Developer

Required Skills:
- Java
- Spring Boot
- REST APIs
- SQL
- AWS
- Microservices
- Git
- Docker

Preferred Skills:
- Kubernetes
- CI/CD
- Linux

Experience:
0-2 years

Responsibilities:
Develop scalable backend APIs using Java and Spring Boot.
Work with SQL databases and deploy applications on AWS.
Collaborate with frontend developers and write clean, maintainable code.
"""
required_skills = extract_required_skills(job_description)

# -------------------------------
# Generate Job Embedding
# -------------------------------
job_embedding = generate_embedding(job_description).astype("float32")

job_embedding = np.expand_dims(job_embedding, axis=0)

# Normalize for Cosine Similarity
faiss.normalize_L2(job_embedding)

# -------------------------------
# Search FAISS Index
# -------------------------------
similarities, indices = index.search(job_embedding, 3)

# -------------------------------
# Rank Candidates
# -------------------------------
results = rank_candidates(indices, similarities, resume_names)

print("\n========== AI Resume Summary ==========\n")

summary = generate_resume_summary(
    resume_texts[0],
    job_description
)

print(summary)
# -------------------------------
# Display Results
# -------------------------------
print("\n========== Candidate Ranking ==========\n")

for candidate in results:

    resume_name = candidate["Resume"]

    # Find corresponding resume text
    resume_index = resume_names.index(resume_name)
    resume_text = resume_texts[resume_index]

    matched, missing = match_skills(resume_text, required_skills)

    print(f"🏆 Rank: {candidate['Rank']}")
    print(f"📄 Resume: {candidate['Resume']}")
    print(f"📊 Similarity Score: {candidate['Similarity Score']}%")
    print(f"⭐ Match Level: {candidate['Match Level']}")

    print("\n✅ Matched Skills:")
    if matched:
        for skill in matched:
            print(f"   ✔ {skill}")
    else:
        print("   None")

    print("\n❌ Missing Skills:")
    if missing:
        for skill in missing:
            print(f"   ✘ {skill}")
    else:
        print("   None")

    print("-" * 60)