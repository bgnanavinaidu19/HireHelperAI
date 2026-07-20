def get_match_level(score):
    """
    Returns a recruiter-grade candidate match tier based on hybrid ATS score.
    """
    if score >= 75.0:
        return "🟢 Tier 1 — Strong Candidate"
    elif score >= 60.0:
        return "🟡 Tier 2 — Qualified Candidate"
    elif score >= 45.0:
        return "🟠 Tier 3 — Potential Match"
    else:
        return "🔴 Unqualified / Weak Match"


def rank_candidates(indices, similarities, resume_names):
    """
    Creates recruiter-friendly ranked candidate results.
    """
    ranked_results = []

    for i, idx in enumerate(indices[0]):
        similarity_score = round(float(similarities[0][i] * 100), 2)
        ranked_results.append({
            "Rank": i + 1,
            "Resume": resume_names[idx],
            "Similarity Score": similarity_score,
            "Match Level": get_match_level(similarity_score)
        })

    return ranked_results