def rank_results(query, documents):
    cleaned = query.strip().lower()
    if not cleaned:
        return []
    results = []
    for doc in documents:
        body = doc.get("body", "").lower()
        if cleaned in body:
            results.append(doc["id"])
    return results
