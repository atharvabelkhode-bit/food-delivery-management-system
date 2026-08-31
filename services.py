"""Business rules for pricing, cart, filtering and order creation."""
from __future__ import annotations
from datetime import datetime
from models import Order

PROMOS = {"WELCOME50": (50.0, "₹50 off your first feast"), "FLOW10": (0.10, "10% off up to ₹100"), "FREEDEL": ("delivery", "Free delivery")}

def money(value: float) -> str: return f"₹{value:,.0f}"

def cart_lines(items: dict[str, int], foods: list[dict]) -> list[dict]:
    index = {food["id"]: food for food in foods}; lines = []
    for food_id, qty in items.items():
        food = index.get(food_id)
        if food and qty > 0: lines.append({**food, "quantity": qty, "line_total": food["price"] * qty})
    return lines

def totals(lines: list[dict], promo: str = "") -> dict[str, float]:
    subtotal = sum(line["line_total"] for line in lines); platform = 12 if subtotal else 0
    delivery = 39 if subtotal < 399 and subtotal else 0; tax = round(subtotal * .05, 2); discount = 0
    code = promo.strip().upper()
    if code in PROMOS:
        rule = PROMOS[code][0]
        discount = delivery if rule == "delivery" else (min(subtotal * rule, 100) if isinstance(rule, float) and rule < 1 else min(float(rule), subtotal))
        if rule == "delivery": delivery = 0
    return {"subtotal": subtotal, "platform_fee": platform, "delivery_fee": delivery, "tax": tax, "discount": discount, "total": max(0, subtotal + platform + delivery + tax - discount)}

def create_order(customer_id: str, restaurant_id: str, lines: list[dict], summary: dict, address: str, instructions: str, payment: str) -> Order:
    stamp = datetime.now().strftime("%m%d%H%M%S")
    order_items = [{"food_id": x["id"], "name": x["name"], "price": x["price"], "quantity": x["quantity"], "line_total": x["line_total"]} for x in lines]
    return Order(id=f"FF-{stamp}", customer_id=customer_id, restaurant_id=restaurant_id, items=order_items, **summary, address=address, instructions=instructions, payment_method=payment)
