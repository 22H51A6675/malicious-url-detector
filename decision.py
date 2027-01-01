def decide(primary, structural):
    """Keep primary alerts as at least a review. Scores are on a 0–100 scale."""
    if primary >= 50 and structural >= 60:
        return "Flagged"
    if primary >= 50 or structural >= 90:
        return "Needs review"
    return "Low score"
