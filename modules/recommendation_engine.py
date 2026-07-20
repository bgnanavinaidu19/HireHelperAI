from modules.config import logger


def generate_recruiter_summary(candidates_list):
    """
    Generates a high-level summary overview of candidate evaluations for recruiters.
    """
    if not candidates_list:
        return "No candidate records available."

    total = len(candidates_list)
    top = candidates_list[0]
    excellent_count = sum(1 for c in candidates_list if "Excellent" in c.get("Match Level", ""))
    good_count = sum(1 for c in candidates_list if "Good" in c.get("Match Level", ""))

    summary_text = (
        f"Evaluated {total} candidate(s). Top candidate is **{top.get('name')}** "
        f"with a Hybrid Score of **{top.get('hybrid_score')}%** ({top.get('Match Level')}).\n\n"
        f"- Excellent Matches: {excellent_count}\n"
        f"- Good Matches: {good_count}\n"
    )
    return summary_text


def recommend_top_candidates(candidates_list, top_n=3):
    """
    Returns the top N recommended candidates.
    """
    sorted_candidates = sorted(candidates_list, key=lambda x: x.get("hybrid_score", 0), reverse=True)
    return sorted_candidates[:top_n]
