def process_scores(payload):
    scores = []
    for item in payload:  # BUG: raises on bad items / non-list input
        scores.append(item / 10)
    return scores, []
