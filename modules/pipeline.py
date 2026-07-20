import faiss
import numpy as np
from modules.config import logger, DEFAULT_WEIGHTS
from modules.resume_parser import extract_text_from_pdf
from modules.embeddings import generate_embedding
from modules.faiss_index import create_faiss_index
from modules.structured_extractor import extract_structured_resume, extract_structured_jd
from modules.skill_matcher import match_skills_advanced, extract_required_skills
from modules.requirement_matcher import match_requirements
from modules.hybrid_scorer import calculate_hybrid_score
from modules.candidate_ranker import get_match_level
from modules.summary_generator import generate_resume_summary
from modules.interview_generator import generate_interview_questions
from modules.history_manager import save_analysis_run


def calibrate_semantic_similarity(raw_sim_percent):
    """
    Calibrates Sentence-BERT Cosine Similarity raw inner product percentage (0-100)
    into a realistic, recruiter-friendly semantic similarity score (0-100%).
    Raw cosine similarity for all-MiniLM-L6-v2 typically spans 0.15 to 0.70 (15% to 70%).
    """
    cosine_sim = raw_sim_percent / 100.0
    
    min_bound = 0.15
    max_bound = 0.70
    
    if cosine_sim <= min_bound:
        calibrated = (cosine_sim / min_bound) * 5.0
    else:
        scaled = (cosine_sim - min_bound) / (max_bound - min_bound)
        calibrated = 5.0 + scaled * 95.0
        
    return round(max(0.0, min(100.0, calibrated)), 2)


def analyze_candidates(job_description, uploaded_files, weights=None):
    """
    Commercial-Grade Backend Pipeline for HireHelper AI ATS.
    Coordinates text cleaning, multi-source skill harvesting, 20+ field candidate extraction,
    multi-pass skill matching, gatekeeper validation, hybrid scoring, and executive reporting.
    """
    logger.info("Initializing HireHelper AI commercial-grade analysis pipeline.")
    
    if weights is None:
        weights = DEFAULT_WEIGHTS.copy()
        
    resume_texts = []
    embeddings = []
    resume_filenames = []
    
    # --------------------------------------------------
    # Step 1: Job Description Structured Extraction & Embedding
    # --------------------------------------------------
    logger.info("Extracting structured Job Description requirements.")
    structured_jd = extract_structured_jd(job_description)
    
    logger.info("Generating Job Description semantic embedding.")
    job_embedding = generate_embedding(job_description).astype("float32")
    job_embedding = np.expand_dims(job_embedding, axis=0)
    faiss.normalize_L2(job_embedding)
    
    # --------------------------------------------------
    # Step 2: PDF Text Cleaning & Deep Resume Extraction
    # --------------------------------------------------
    structured_resumes = {}
    
    for uploaded_file in uploaded_files:
        import os
        if isinstance(uploaded_file, str):
            filename = os.path.basename(uploaded_file)
        else:
            filename = uploaded_file.name
        logger.info(f"Parsing and cleaning resume file: {filename}")
        
        text = extract_text_from_pdf(uploaded_file)
        resume_texts.append(text)
        resume_filenames.append(filename)
        
        embedding = generate_embedding(text)
        embeddings.append(embedding)
        
        structured_resume = extract_structured_resume(text)
        
        if not structured_resume.get("name"):
            structured_resume["name"] = filename.replace(".pdf", "").replace("_", " ").title()
            
        structured_resumes[filename] = {
            "text": text,
            "structured": structured_resume
        }

    # --------------------------------------------------
    # Step 3: Semantic Similarity Search via FAISS
    # --------------------------------------------------
    logger.info("Building FAISS index and searching candidate semantic similarity.")
    index = create_faiss_index(embeddings)
    
    similarities, indices = index.search(job_embedding, len(resume_filenames))
    
    semantic_scores = {}
    for i, idx in enumerate(indices[0]):
        raw_sim = float(similarities[0][i] * 100)
        calibrated = calibrate_semantic_similarity(raw_sim)
        semantic_scores[resume_filenames[idx]] = calibrated
        
    # --------------------------------------------------
    # Step 4: Hybrid Scoring & Component Matching
    # --------------------------------------------------
    candidates_pool = []
    
    def is_valid_requirement(val):
        if not val:
            return False
        v_clean = str(val).lower().strip()
        if v_clean in ["none", "na", "n/a", "none specified", "none required", "not specified", "not required", "na.", "n/a.", "any", "no requirement", "null", "undefined", "none."]:
            return False
        import re
        if not re.search(r"[a-z0-9]", v_clean):
            return False
        return True

    def is_valid_skill(val):
        if not val:
            return False
        v_clean = str(val).lower().strip()
        if v_clean in ["none", "na", "n/a", "none specified", "none required", "not specified", "any", "none."]:
            return False
        return True

    raw_req_skills = structured_jd.get("required_skills", []) or []
    req_skills = [s for s in raw_req_skills if is_valid_skill(s)]
    
    # JD Skill Fallback: If structured JD returned empty skills, extract directly from JD text
    if not req_skills:
        req_skills = extract_required_skills(job_description)
    
    raw_pref_skills = structured_jd.get("preferred_skills", []) or []
    pref_skills = [s for s in raw_pref_skills if is_valid_skill(s)]
    
    has_requirements_jd = False
    for r_field in ["cgpa", "degree", "graduation_year", "experience"]:
        val = structured_jd.get(r_field, "")
        if is_valid_requirement(val):
            has_requirements_jd = True
            break
    
    has_required_skills = len(req_skills) > 0
    has_preferred_skills = len(pref_skills) > 0
            
    active_categories = {
        "semantic": True,
        "skills": has_required_skills,
        "requirements": has_requirements_jd,
        "bonus": has_preferred_skills
    }
    
    logger.info(f"Active scoring categories: semantic=True, skills={has_required_skills} ({len(req_skills)} req skills), "
                f"requirements={has_requirements_jd}, bonus={has_preferred_skills} ({len(pref_skills)} pref skills)")
    
    for filename, data in structured_resumes.items():
        resume_text = data["text"]
        structured_resume = data["structured"]
        
        semantic_score = semantic_scores[filename]
        
        # Advanced skill matching using harvested skills
        cand_harvested_skills = structured_resume.get("skills", [])
        skill_res = match_skills_advanced(
            cand_harvested_skills, 
            req_skills, 
            pref_skills
        )
        matched_count = len(skill_res["matched_required"])
        
        if active_categories["skills"] and len(req_skills) > 0:
            skill_score = round((matched_count / len(req_skills)) * 100.0, 2)
        else:
            skill_score = 0.0
            
        if active_categories["bonus"] and len(pref_skills) > 0:
            bonus_score = round((len(skill_res["matched_preferred"]) / len(pref_skills)) * 100.0, 2)
        else:
            bonus_score = 0.0
            
        # Requirements match & Gatekeeper validation
        req_res = match_requirements(structured_resume, structured_jd, matched_skills_count=matched_count)
        cand_has_reqs = req_res["has_requirements"] and has_requirements_jd

        requirement_score = round(req_res.get("overall_score", 0.0), 2) if cand_has_reqs else 0.0
        
        cand_active_categories = {
            "semantic": True,
            "skills": active_categories["skills"],
            "requirements": cand_has_reqs,
            "bonus": active_categories["bonus"]
        }

        # Calculate Recruiter-Grade Hybrid Score
        hybrid_result = calculate_hybrid_score(
            semantic_score=semantic_score,
            skill_score=skill_score,
            requirement_score=requirement_score,
            bonus_score=bonus_score,
            weights=weights,
            active_categories=cand_active_categories,
            matched_skills_count=matched_count,
            has_failed_gatekeeper=req_res.get("has_failed_gatekeeper", False)
        )

        hybrid_score = hybrid_result["overall_score"]
        
        logger.info(f"Generating Executive Summary for {structured_resume.get('name')}.")
        summary = generate_resume_summary(resume_text, job_description, structured_resume=structured_resume, skill_res=skill_res)
        
        logger.info(f"Generating Tailored Interview Questions for {structured_resume.get('name')}.")
        interview_qs = generate_interview_questions(resume_text, job_description, structured_resume=structured_resume)
        
        candidates_pool.append({
            "Resume": filename,
            "name": structured_resume.get("name"),
            "email": structured_resume.get("email", ""),
            "phone": structured_resume.get("phone", ""),
            "linkedin": structured_resume.get("linkedin", ""),
            "github": structured_resume.get("github", ""),
            "university": structured_resume.get("university", ""),
            "degree": structured_resume.get("degree", ""),
            "branch": structured_resume.get("branch", ""),
            "cgpa": structured_resume.get("cgpa", ""),
            "percentage": structured_resume.get("percentage", ""),
            "graduation_year": structured_resume.get("graduation_year", ""),
            "experience": structured_resume.get("experience", ""),
            "skills": cand_harvested_skills,
            "programming_languages": structured_resume.get("programming_languages", []),
            "frameworks": structured_resume.get("frameworks", []),
            "databases": structured_resume.get("databases", []),
            "cloud_devops": structured_resume.get("cloud_devops", []),
            "ai_ml_skills": structured_resume.get("ai_ml_skills", []),
            "soft_skills": structured_resume.get("soft_skills", []),
            "projects": structured_resume.get("projects", []),
            "experience_details": structured_resume.get("experience_details", []),
            "certifications": structured_resume.get("certifications", []),
            "achievements": structured_resume.get("achievements", []),
            "publications": structured_resume.get("publications", []),
            "matched_skills": skill_res["matched_required"],
            "missing_skills": skill_res["missing_required"],
            "matched_preferred": skill_res["matched_preferred"],
            "missing_preferred": skill_res["missing_preferred"],
            "requirement_checks": req_res["requirement_checks"],
            "semantic_score": semantic_score,
            "Similarity Score": semantic_score,
            "skill_score": skill_score,
            "requirement_score": requirement_score,
            "bonus_score": bonus_score,
            "hybrid_score": hybrid_score,
            "hybrid_breakdown": hybrid_result["breakdown"],
            "has_skills": active_categories["skills"],
            "has_requirements": cand_has_reqs,
            "has_bonus": active_categories["bonus"],
            "Summary": summary,
            "summary": summary,
            "interview_questions": interview_qs,
            "Interview Questions": interview_qs
        })
        
    # --------------------------------------------------
    # Step 5: Rank & Sort Candidates
    # --------------------------------------------------
    candidates_pool.sort(key=lambda x: x["hybrid_score"], reverse=True)
    
    for i, candidate in enumerate(candidates_pool):
        candidate["Rank"] = i + 1
        candidate["Match Level"] = get_match_level(candidate["hybrid_score"])
            
    # --------------------------------------------------
    # Step 6: Save Run to SQLite Database History
    # --------------------------------------------------
    try:
        save_analysis_run(job_description, candidates_pool)
    except Exception as e:
        logger.error(f"Failed to persist run results in database: {e}")
        
    logger.info("HireHelper AI pipeline execution completed successfully.")
    return candidates_pool