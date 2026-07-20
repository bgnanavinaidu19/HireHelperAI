import sqlite3
import json
from datetime import datetime
from modules.config import logger, DB_PATH


def init_db():
    """
    Initializes the SQLite database tables if they do not exist.
    """
    logger.info("Initializing SQLite database.")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create runs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS runs (
            run_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            job_description TEXT NOT NULL
        )
    """)
    
    # Create candidate results table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidate_results (
            result_id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id INTEGER NOT NULL,
            candidate_name TEXT NOT NULL,
            rank INTEGER NOT NULL,
            hybrid_score REAL NOT NULL,
            semantic_score REAL NOT NULL,
            skill_score REAL NOT NULL,
            requirement_score REAL NOT NULL,
            bonus_score REAL NOT NULL,
            summary TEXT,
            interview_questions TEXT,
            matched_skills TEXT,
            missing_skills TEXT,
            structured_resume TEXT,
            FOREIGN KEY (run_id) REFERENCES runs (run_id) ON DELETE CASCADE
        )
    """)
    
    conn.commit()
    conn.close()
    logger.info("Database initialized successfully.")


def save_analysis_run(job_description, candidates_list):
    """
    Saves an analysis run and its candidate rankings.
    """
    logger.info("Saving analysis run to history database.")
    init_db()  # Ensure tables exist
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Save the run meta
    cursor.execute(
        "INSERT INTO runs (timestamp, job_description) VALUES (?, ?)",
        (timestamp, job_description)
    )
    run_id = cursor.lastrowid
    
    # Save each candidate
    for c in candidates_list:
        # Convert structured lists into JSON strings for database storage
        matched_str = json.dumps(c.get("matched_skills", []))
        missing_str = json.dumps(c.get("missing_skills", []))
        
        # Candidate structured data object (includes complete match context)
        struct_res = {
            "name": c.get("name", ""),
            "email": c.get("email", ""),
            "phone": c.get("phone", ""),
            "skills": c.get("skills", []),
            "projects": c.get("projects", []),
            "education": c.get("education", []),
            "cgpa": c.get("cgpa", ""),
            "degree": c.get("degree", ""),
            "graduation_year": c.get("graduation_year", ""),
            "experience": c.get("experience", ""),
            "certifications": c.get("certifications", []),
            "matched_preferred": c.get("matched_preferred", []),
            "missing_preferred": c.get("missing_preferred", []),
            "requirement_checks": c.get("requirement_checks", {}),
            "has_skills": c.get("has_skills", True),
            "has_requirements": c.get("has_requirements", True),
            "has_bonus": c.get("has_bonus", True),
            "hybrid_breakdown": c.get("hybrid_breakdown", {})
        }
        struct_res_str = json.dumps(struct_res)
        
        cursor.execute("""
            INSERT INTO candidate_results (
                run_id, candidate_name, rank, hybrid_score, semantic_score, 
                skill_score, requirement_score, bonus_score, summary, 
                interview_questions, matched_skills, missing_skills, structured_resume
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            run_id,
            c.get("name", c.get("Resume", "Unknown Candidate")),
            c.get("Rank", 1),
            c.get("hybrid_score", 0.0),
            c.get("semantic_score", 0.0),
            c.get("skill_score", 0.0),
            c.get("requirement_score", 0.0),
            c.get("bonus_score", 0.0),
            c.get("Summary", c.get("summary", "")),
            c.get("interview_questions", ""),
            matched_str,
            missing_str,
            struct_res_str
        ))
        
    conn.commit()
    conn.close()
    logger.info(f"Analysis run saved. Run ID: {run_id}")
    return run_id


def get_all_runs():
    """
    Returns metadata list of all saved runs, sorted by timestamp descending.
    """
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT run_id, timestamp, job_description FROM runs ORDER BY timestamp DESC")
    rows = cursor.fetchall()
    
    runs = []
    for r in rows:
        runs.append({
            "run_id": r[0],
            "timestamp": r[1],
            "job_description": r[2]
        })
        
    conn.close()
    return runs


def get_run_details(run_id):
    """
    Retrieves full details of a saved run, including all candidates.
    """
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Get run details
    cursor.execute("SELECT timestamp, job_description FROM runs WHERE run_id = ?", (run_id,))
    run_row = cursor.fetchone()
    if not run_row:
        conn.close()
        return None
        
    run_meta = {
        "run_id": run_id,
        "timestamp": run_row[0],
        "job_description": run_row[1]
    }
    
    # Get candidate results
    cursor.execute("""
        SELECT 
            candidate_name, rank, hybrid_score, semantic_score, skill_score, 
            requirement_score, bonus_score, summary, interview_questions, 
            matched_skills, missing_skills, structured_resume 
        FROM candidate_results 
        WHERE run_id = ?
        ORDER BY rank ASC
    """, (run_id,))
    
    cand_rows = cursor.fetchall()
    candidates = []
    
    for row in cand_rows:
        matched = json.loads(row[9])
        missing = json.loads(row[10])
        struct_res = json.loads(row[11])
        
        # Derive Match Level from hybrid score
        score = row[2]
        if score >= 75:
            match_level = "🟢 Excellent Match"
        elif score >= 60:
            match_level = "🟡 Good Match"
        elif score >= 45:
            match_level = "🟠 Average Match"
        else:
            match_level = "🔴 Weak Match"
        
        default_req_checks = {
            "CGPA": {"status": "N/A", "details": "Loaded from history."},
            "Work Experience": {"status": "N/A", "details": "Loaded from history."},
            "Education Degree": {"status": "N/A", "details": "Loaded from history."},
            "Graduation Year": {"status": "N/A", "details": "Loaded from history."}
        }
        
        req_checks = struct_res.get("requirement_checks") or default_req_checks
        
        c = {
            "Resume": row[0],
            "name": struct_res.get("name", row[0]),
            "email": struct_res.get("email", ""),
            "phone": struct_res.get("phone", ""),
            "Rank": row[1],
            "hybrid_score": row[2],
            "Similarity Score": row[3], # backwards compatibility mapping
            "semantic_score": row[3],
            "skill_score": row[4],
            "requirement_score": row[5],
            "bonus_score": row[6],
            "Match Level": match_level,
            "Summary": row[7],
            "summary": row[7],
            "interview_questions": row[8],
            "matched_skills": matched,
            "Matched Skills": matched, # backwards compatibility
            "missing_skills": missing,
            "Missing Skills": missing, # backwards compatibility
            "matched_preferred": struct_res.get("matched_preferred", []),
            "missing_preferred": struct_res.get("missing_preferred", []),
            "requirement_checks": req_checks,
            "has_skills": struct_res.get("has_skills", len(matched) > 0),
            "has_requirements": struct_res.get("has_requirements", True),
            "has_bonus": struct_res.get("has_bonus", len(struct_res.get("matched_preferred", [])) > 0),
            "hybrid_breakdown": struct_res.get("hybrid_breakdown", {}),
            "skills": struct_res.get("skills", []),
            "projects": struct_res.get("projects", []),
            "education": struct_res.get("education", []),
            "cgpa": struct_res.get("cgpa", ""),
            "degree": struct_res.get("degree", ""),
            "graduation_year": struct_res.get("graduation_year", ""),
            "experience": struct_res.get("experience", ""),
            "certifications": struct_res.get("certifications", [])
        }
        candidates.append(c)
        
    conn.close()
    return {
        "meta": run_meta,
        "candidates": candidates
    }


def delete_run(run_id):
    """
    Deletes a run and all associated results.
    """
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM runs WHERE run_id = ?", (run_id,))
    conn.commit()
    conn.close()
    logger.info(f"Run ID {run_id} deleted from database.")
