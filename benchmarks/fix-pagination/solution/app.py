def paginate(items, page, per_page):
    if page < 1 or per_page < 1: return []
    start = (page - 1) * per_page
    return list(items[start:start + per_page])
