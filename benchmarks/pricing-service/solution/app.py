def calculate_price(subtotal, discount_pct=0, tax_pct=0):
    if subtotal < 0 or discount_pct < 0 or tax_pct < 0:
        raise ValueError("inputs must be non-negative")
    discounted = subtotal * (1 - discount_pct / 100)
    total = discounted * (1 + tax_pct / 100)
    return round(total, 2)
