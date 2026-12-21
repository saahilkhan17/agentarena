def _price(qty, unit):
    subtotal = qty * unit
    discounted = subtotal * 0.9 if subtotal >= 100 else subtotal
    return round(discounted * 1.1, 2)

def price_book(qty, unit): return _price(qty, unit)
def price_game(qty, unit): return _price(qty, unit)
def price_accessory(qty, unit): return _price(qty, unit)
