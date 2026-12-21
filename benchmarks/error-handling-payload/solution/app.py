def process_scores(payload):
    if not isinstance(payload, list):
        return [], ["payload must be a list"]
    scores, errors = [], []
    for i, item in enumerate(payload):
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            errors.append(f"item {i}: not a number")
            continue
        scores.append(item / 10)
    return scores, errors
