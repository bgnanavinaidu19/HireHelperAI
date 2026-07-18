from modules.resume_parser import extract_text_from_pdf
from modules.embeddings import generate_embedding
from modules.faiss_index import create_faiss_index
from modules.candidate_ranker import rank_candidates
from modules.skill_matcher import extract_required_skills, match_skills
from modules.summary_generator import generate_resume_summary

import faiss
import numpy as np


def analyze_candidates(job_description, uploaded_files):
    """
    Complete backend pipeline for HireHelper AI.
    Returns ranked candidates with skill matching and AI summaries.
    """

    resume_texts = []
    embeddings = []
    resume_names = []

    # -------------------------------
    # Read uploaded resumes
    # -------------------------------
    for uploaded_file in uploaded_files:

        text = extract_text_from_pdf(uploaded_file)
        embedding = generate_embedding(text)

        resume_texts.append(text)
        embeddings.append(embedding)
        resume_names.append(uploaded_file.name)

    # -------------------------------
    # Create FAISS Index
    # -------------------------------
    index = create_faiss_index(embeddings)

    # -------------------------------
    # Job Description Embedding
    # -------------------------------
    job_embedding = generate_embedding(job_description).astype("float32")
    job_embedding = np.expand_dims(job_embedding, axis=0)

    # Normalize for Cosine Similarity
    faiss.normalize_L2(job_embedding)

    # -------------------------------
    # Search Similar Candidates
    # -------------------------------
    similarities, indices = index.search(
        job_embedding,
        len(resume_names)
    )

    # -------------------------------
    # Ranking
    # -------------------------------
    ranked_results = rank_candidates(
        indices,
        similarities,
        resume_names
    )

    # -------------------------------
    # Skill Extraction
    # -------------------------------
    required_skills = extract_required_skills(job_description)

    final_results = []

    for candidate in ranked_results:

        resume_name = candidate["Resume"]

        resume_index = resume_names.index(resume_name)
        resume_text = resume_texts[resume_index]

        matched_skills, missing_skills = match_skills(
            resume_text,
            required_skills
        )

        summary = generate_resume_summary(
            resume_text,
            job_description
        )

        final_results.append({
            "Rank": candidate["Rank"],
            "Resume": candidate["Resume"],
            "Similarity Score": candidate["Similarity Score"],
            "Match Level": candidate["Match Level"],
            "Matched Skills": matched_skills,
            "Missing Skills": missing_skills,
            "Summary": summary
        })

    return final_results