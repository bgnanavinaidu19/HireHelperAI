import re
from modules.config import logger

NA_VALUES = {"", "na", "n/a", "none", "null", "undefined", None}


def extract_first_float(value):
    if value is None:
        return None
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)", str(value))
    return float(m.group(1)) if m else None


def is_missing(value):
    if value is None:
        return True
    return str(value).strip().lower() in NA_VALUES


def get_degree_level(degree):
    if not degree:
        return 0
    d = str(degree).lower().replace(".", "").replace(" ", "").replace("'", "")
    if any(x in d for x in ["phd", "doctorate", "doctor"]):
        return 4
    if any(x in d for x in ["master", "mtech", "me", "ms", "mba", "mca", "msc"]):
        return 3
    if any(x in d for x in ["bachelor", "btech", "be", "bsc", "bca", "ba", "bs", "degree"]):
        return 2
    if any(x in d for x in ["diploma", "associate"]):
        return 1
    return 0


def check_cgpa(candidate, required):
    if is_missing(required):
        return "N/A", "CGPA threshold not specified in Job Description."
    r = extract_first_float(required)
    if r is None:
        return "N/A", "Invalid CGPA requirement format."
    c = extract_first_float(candidate)
    if c is None:
        return "FAIL", f"Candidate CGPA missing (Required >= {r:.2f})"
    
    # Scale normalization if one is 10-point and other is 4-point
    if c <= 4.0 and r > 4.0:
        c_scaled = c * 2.5
    elif c > 4.0 and r <= 4.0:
        c_scaled = c / 2.5
    else:
        c_scaled = c

    if c_scaled >= r:
        return "PASS", f"Satisfied: {c:.2f} >= {r:.2f}"
    else:
        return "FAIL", f"Unmet: {c:.2f} < {r:.2f}"


def check_experience(candidate, required):
    if is_missing(required):
        return "N/A", "Experience threshold not specified in Job Description."
    r = extract_first_float(required)
    if r is None:
        return "N/A", "Invalid Experience requirement format."
    c = extract_first_float(candidate) or 0.0

    if c >= r:
        return "PASS", f"Satisfied: {c:.1f} yrs >= {r:.1f} yrs"
    else:
        return "FAIL", f"Unmet: {c:.1f} yrs < {r:.1f} yrs"


def check_degree(candidate, required):
    if is_missing(required):
        return "N/A", "Degree threshold not specified in Job Description."
    c_lvl = get_degree_level(candidate)
    r_lvl = get_degree_level(required)
    
    if c_lvl == 0:
        return "FAIL", f"Candidate degree missing (Required: {required})"
    if c_lvl >= r_lvl:
        return "PASS", f"Satisfied: {candidate} satisfies {required}"
    else:
        return "FAIL", f"Unmet: {candidate} does not meet {required}"


def check_graduation_year(candidate, required):
    if is_missing(required):
        return "N/A", "Graduation year threshold not specified in Job Description."
    r = extract_first_float(required)
    if r is None:
        return "N/A", "Invalid Graduation Year format."
    c = extract_first_float(candidate)
    if c is None:
        return "FAIL", f"Candidate graduation year missing (Required >= {int(r)})"

    if c >= r:
        return "PASS", f"Satisfied: {int(c)} >= {int(r)}"
    else:
        return "FAIL", f"Unmet: {int(c)} < {int(r)}"


def match_requirements(structured_resume, structured_jd, matched_skills_count=1):
    """
    Recruiter-Grade Hard Requirements Validator.
    Acts as a gatekeeper for candidate eligibility.
    """
    logger.info("Running recruiter-grade requirement matching.")

    checks = {
        "CGPA": dict(zip(("status", "details"), check_cgpa(structured_resume.get("cgpa"), structured_jd.get("cgpa")))),
        "Work Experience": dict(zip(("status", "details"), check_experience(structured_resume.get("experience"), structured_jd.get("experience")))),
        "Education Degree": dict(zip(("status", "details"), check_degree(structured_resume.get("degree"), structured_jd.get("degree")))),
        "Graduation Year": dict(zip(("status", "details"), check_graduation_year(structured_resume.get("graduation_year"), structured_jd.get("graduation_year")))),
    }

    applicable = {k: v for k, v in checks.items() if v["status"] != "N/A"}
    passed = [v for v in applicable.values() if v["status"] == "PASS"]
    failed = [v for v in applicable.values() if v["status"] == "FAIL"]

    has_requirements = len(applicable) > 0

    if not has_requirements:
        score = 0.0
    else:
        # Gatekeeper Rule: If candidate matched 0 skills when skills were required, requirement score is penalized
        if matched_skills_count == 0 and len(failed) > 0:
            score = 0.0
        else:
            score = round((len(passed) / len(applicable)) * 100.0, 2)

    has_failed_gatekeeper = len(failed) > 0 or (matched_skills_count == 0 and has_requirements)

    logger.info(f"Requirement score: {score} (has_requirements={has_requirements}, passed={len(passed)}/{len(applicable)})")

    return {
        "requirement_checks": checks,
        "applicable_checks": applicable,
        "overall_score": score,
        "has_requirements": has_requirements,
        "has_failed_gatekeeper": has_failed_gatekeeper,

        # Backward compatibility
        "checks": checks,
        "score": score,
        "passed_checks": len(passed),
        "skill_match": {
            "status": "N/A",
            "details": "Handled separately by skill matcher."
        },
        "degree_match": checks["Education Degree"],
        "cgpa_match": checks["CGPA"],
        "experience_match": checks["Work Experience"],
        "graduation_match": checks["Graduation Year"],
    }
