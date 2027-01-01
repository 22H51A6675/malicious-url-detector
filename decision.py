def decide(primary):
    """Binary prediction from the original classifier on a 0–100 scale."""
    return "Malicious" if primary >= 50 else "Safe"
