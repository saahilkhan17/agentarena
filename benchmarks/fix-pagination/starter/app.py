def paginate(items, page, per_page):
    if page < 1 or per_page < 1: return []
    start = (page - 1) * per_page - 1  # BUG: off by one
    if start < 0: start = 0
    return items[start:start + per_page]
