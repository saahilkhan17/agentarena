import re


def _tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def rank_results(query, documents):
    phrase = query.strip().lower()
    if not phrase:
        return []
    terms = set(_tokenize(phrase))
    if not terms:
        terms = set(phrase.split())
    multi_term = len(terms) > 1

    scored = []
    for doc in documents:
        title = (doc.get("title") or "").lower()
        body = (doc.get("body") or "").lower()
        title_tokens = set(_tokenize(title))
        body_tokens = set(_tokenize(body))

        score = 0
        for term in terms:
            if term in title_tokens:
                score += 3
            if term in body_tokens:
                score += 1

        if multi_term:
            if phrase in title:
                score += 5
            if phrase in body:
                score += 2

        if score > 0:
            scored.append((doc["id"], score))

    scored.sort(key=lambda item: (-item[1], item[0]))
    return [doc_id for doc_id, _ in scored]
