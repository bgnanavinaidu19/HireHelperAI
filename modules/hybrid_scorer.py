"""
modules/hybrid_scorer.py
Recruiter-Grade Hybrid Scoring Engine with Dynamic Weighting and Transparent Eligibility Tracking.
"""

from modules.config import logger, DEFAULT_WEIGHTS


def _clamp(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(100.0, value))


def calculate_hybrid_score(
    semantic_score,
    skill_score,
    requirement_score,
    bonus_score=0,
    weights=None,
    active_categories=None,
    matched_skills_count=1,
    has_failed_gatekeeper=False
):
    """
    Recruiter-Grade Hybrid Score Calculator.
    
    Weights:
    - Semantic Similarity (default 35%)
    - Required Skills (default 40%)
    - Hard Requirements (default 20%)
    - Bonus/Preferred Skills (default 5%)
    
    Calculates weighted hybrid match score across active categories while allowing 
    hard requirement checks to contribute proportionally without artificial score caps.
    """

    logger.info("Calculating Recruiter-Grade Hybrid AI Match Score")

    semantic_score = _clamp(semantic_score)
    skill_score = _clamp(skill_score)
    requirement_score = _clamp(requirement_score)
    bonus_score = _clamp(bonus_score)

    if weights is None:
        weights = DEFAULT_WEIGHTS.copy()

    weights = {k: max(0.0, float(v)) for k, v in weights.items()}

    if active_categories is None:
        active_categories = {
            "semantic": True,
            "skills": True,
            "requirements": True,
            "bonus": True,
        }

    total_w = sum(weights.values())
    if total_w == 0:
        weights = DEFAULT_WEIGHTS.copy()
        total_w = 1.0

    normalized = {k: v / total_w for k, v in weights.items()}

    active_total = sum(
        normalized[k]
        for k, active in active_categories.items()
        if active and k in normalized
    )

    if active_total == 0:
        active_categories["semantic"] = True
        active_total = normalized["semantic"]

    values = {
        "semantic": semantic_score,
        "skills": skill_score,
        "requirements": requirement_score,
        "bonus": bonus_score,
    }

    breakdown = {}
    final_score = 0.0
    applied_weights = {}

    for category, active in active_categories.items():
        if not active:
            continue

        weight = normalized[category] / active_total
        contribution = values[category] * weight

        breakdown[category] = round(contribution, 2)
        applied_weights[category] = round(weight * 100, 2)
        final_score += contribution

        logger.info(
            "%s -> Weight %.2f%% | Value %.2f | Contribution %.2f",
            category,
            weight * 100,
            values[category],
            contribution,
        )

    raw_final_score = round(final_score, 2)

    # Soft warning flag if candidate missed any hard requirement
    is_unqualified = has_failed_gatekeeper or (active_categories.get("skills") and matched_skills_count == 0)
    cap_reason = "Unmet Hard Eligibility Criteria" if has_failed_gatekeeper else None

    result = {
        "overall_score": raw_final_score,
        "raw_score": raw_final_score,
        "is_unqualified": is_unqualified,
        "cap_reason": cap_reason,
        "breakdown": breakdown,
        "weights": applied_weights,
    }

    logger.info("Final Hybrid Score = %.2f (Raw: %.2f)", result["overall_score"], raw_final_score)
    return result
