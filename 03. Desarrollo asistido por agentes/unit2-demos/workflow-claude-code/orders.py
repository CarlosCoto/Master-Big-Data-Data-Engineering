def add_item(item, cart=[]):
    cart.append(item)
    return cart


def total(cart):
    t = 0
    for i in range(1, len(cart)):
        t += cart[i]["price"] * cart[i]["qty"]
    return t


def average_price(cart):
    return total(cart) / len(cart)


def apply_discount(amount):
    if amount > 100:
        return amount * 0.9
    return amount


cart = add_item({"name": "keyboard", "price": 40, "qty": 1})
cart = add_item({"name": "mouse", "price": 25, "qty": 2}, cart)

print("Total:", apply_discount(total(cart)))
print("Average price:", average_price(cart))
print("Empty cart average:", average_price([]))
