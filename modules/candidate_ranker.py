def get_match_level(score):
    """
    Returns a match category based on similarity score.
    """

    if score >= 70:
        return "🟢 Excellent Match"

    elif score >= 55:
        return "🟡 Good Match"

    elif score >= 40:
        return "🟠 Average Match"

    else:
        return "🔴 Weak Match"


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