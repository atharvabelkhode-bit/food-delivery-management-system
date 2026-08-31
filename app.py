from __future__ import annotations
import html
import io
import re
import uuid
from collections import Counter
import pandas as pd
import streamlit as st

from data_store import delete, ensure_data, read, upsert, write
from models import Cart, Customer, FoodItem, Restaurant
from services import PROMOS, cart_lines, create_order, money, totals
from styles import CSS

st.set_page_config(page_title="CraveArc | Delivery, with flavour", page_icon="🍊", layout="wide", initial_sidebar_state="expanded")

STATUS_FLOW = ["Placed", "Preparing", "Out for Delivery", "Delivered"]

def init() -> None:
    ensure_data()
    defaults = {"cart": Cart(), "page": "Home", "role": "Customer", "customer_id": "customer_demo", "selected_restaurant": None, "toast": None}
    for key, value in defaults.items(): st.session_state.setdefault(key, value)
    # Upgrade an early demo profile so it meets the current checkout rules.
    demo = next((x for x in read("customers") if x["id"] == "customer_demo"), None)
    if demo and demo.get("email") == "priya@example.com":
        demo["email"] = "priya@gmail.com"; upsert("customers", demo)

def set_page(page: str) -> None:
    st.session_state.page = page

def notice() -> None:
    if st.session_state.toast:
        st.success(st.session_state.toast); st.session_state.toast = None

def restaurant(item_id: str) -> dict | None: return next((x for x in read("restaurants") if x["id"] == item_id), None)
def food(item_id: str) -> dict | None: return next((x for x in read("foods") if x["id"] == item_id), None)
def customer() -> dict: return next((x for x in read("customers") if x["id"] == st.session_state.customer_id), read("customers")[0])

def status_html(status: str) -> str:
    key = status.lower().replace(" ", "-")
    return f'<span class="status status-{key}">{status}</span>'

def top() -> None:
    a, b = st.columns([6, 1.55], vertical_alignment="center")
    with a:
        st.markdown(f'<div class="app-header"><div><div class="brand">Crave<span>Arc</span></div><div class="tagline">Good food, beautifully delivered</div></div><div class="muted">Hi, <b>{html.escape(customer()["name"].split()[0])}</b> 👋</div></div>', unsafe_allow_html=True)
    with b:
        if st.button(f"🛒 Cart ({sum(st.session_state.cart.items.values())})", use_container_width=True): set_page("Cart & Checkout"); st.rerun()

def valid_phone(value: str) -> bool:
    return bool(re.fullmatch(r"\d{10}", value.strip()))

def valid_email(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", value.strip()))

def receipt_html(order: dict) -> str:
    r = restaurant(order["restaurant_id"]) or {"name": "Restaurant", "emoji": "🍽️"}
    item_rows = "".join(f"<tr><td>{html.escape(item['name'])} × {item['quantity']}</td><td>₹{item['line_total']:,.0f}</td></tr>" for item in order["items"])
    return f'''<!doctype html><html><head><meta charset="utf-8"><title>CraveArc receipt {order['id']}</title><style>body{{font-family:Arial,sans-serif;color:#122033;max-width:650px;margin:32px auto;padding:0 20px}}header{{background:#122b45;color:#fff;padding:28px;border-radius:16px}}h1{{margin:0;font-size:32px}}table{{width:100%;border-collapse:collapse;margin:22px 0}}td{{padding:11px 0;border-bottom:1px solid #e8edf3}}td:last-child{{text-align:right;font-weight:bold}}.total{{font-size:20px;font-weight:bold}}.muted{{color:#64748b}}</style></head><body><header><h1>Crave<span style="color:#ffb39f">Arc</span></h1><p>Payment receipt · {html.escape(order['id'])}</p></header><h2>{html.escape(r['emoji'])} {html.escape(r['name'])}</h2><p class="muted">Ordered {html.escape(order['created_at'].replace('T', ' '))}<br>Delivered to: {html.escape(order['address'])}<br>Payment: {html.escape(order['payment_method'])}</p><table>{item_rows}<tr><td>Item subtotal</td><td>₹{order['subtotal']:,.0f}</td></tr><tr><td>Delivery + platform + tax</td><td>₹{order['delivery_fee'] + order['platform_fee'] + order['tax']:,.0f}</td></tr><tr><td>Discount</td><td>-₹{order['discount']:,.0f}</td></tr><tr class="total"><td>Total paid</td><td>₹{order['total']:,.0f}</td></tr></table><p class="muted">Thanks for choosing CraveArc. This is a digital receipt.</p></body></html>'''

def receipt_download(order: dict, key: str) -> None:
    st.download_button("Download receipt", data=receipt_html(order), file_name=f"CraveArc_{order['id']}_receipt.html", mime="text/html", key=key, use_container_width=True)

def add_to_cart(item: dict) -> None:
    cart = st.session_state.cart
    if not item["available"]: st.warning("This dish is currently unavailable."); return
    if cart.restaurant_id and cart.restaurant_id != item["restaurant_id"]:
        st.warning("Your cart has items from another restaurant. Clear it to start a new order."); return
    cart.restaurant_id = item["restaurant_id"]; cart.items[item["id"]] = cart.items.get(item["id"], 0) + 1
    st.session_state.toast = f"{item['name']} added to your cart."; st.rerun()

def food_card(item: dict, key: str) -> None:
    image_url = item.get("image_url", "").strip()
    visual = f'<img class="food-image" src="{html.escape(image_url, quote=True)}" alt="{html.escape(item["name"])}">' if image_url else item["emoji"]
    st.markdown(f'<div class="food-card"><div class="food-emoji">{visual}</div><div class="card-title">{item["name"]}</div><div class="muted">{item["description"]}</div><div style="margin:.65rem 0"><span class="chip {"" if item["is_veg"] else "orange"}">{"● Veg" if item["is_veg"] else "● Non-veg"}</span>{"<span class=\"chip dark\">Popular</span>" if item.get("popular") else ""}</div><span class="price">{money(item["price"])}</span></div>', unsafe_allow_html=True)
    if st.button("Add to cart" if item["available"] else "Unavailable", key=key, disabled=not item["available"], use_container_width=True): add_to_cart(item)

def restaurant_card(r: dict, key: str) -> None:
    count = sum(1 for item in read("foods") if item["restaurant_id"] == r["id"] and item["available"])
    st.markdown(f'<div class="restaurant-card"><div class="restaurant-emoji">{r["emoji"]}</div><div class="card-title">{r["name"]}</div><div class="muted">{r["cuisine"]} · {r["location"]}</div><div style="margin-top:.6rem"><span class="chip">★ {r["rating"]}</span><span class="chip dark">{r["delivery_time"]}</span></div><div class="muted" style="margin-top:.5rem">{count} dishes ready to order</div></div>', unsafe_allow_html=True)
    if st.button("View menu", key=key, use_container_width=True): st.session_state.selected_restaurant = r["id"]; set_page("Explore"); st.rerun()

def home() -> None:
    st.markdown('<section class="hero"><span class="hero-badge">⚡ Fresh picks. Fast delivery.</span><h1>Cravings, answered beautifully.</h1><p>Discover standout neighbourhood food, build your perfect order, and follow every delicious step to your door.</p></section>', unsafe_allow_html=True)
    search = st.text_input("What are you in the mood for?", placeholder="Search biryani, pizza, healthy bowls…", label_visibility="collapsed")
    if search: st.session_state["search"] = search; set_page("Explore"); st.rerun()
    st.markdown('<h2 class="section-title">Browse by mood</h2><p class="section-sub">Small choices, big flavour.</p>', unsafe_allow_html=True)
    cols = st.columns(4)
    moods = [("🥗", "Feel-good", "Healthy"), ("🍕", "Comfort food", "Italian"), ("🍛", "Big flavour", "North Indian"), ("🥢", "Wok-tossed", "Asian")]
    for col, (emoji, label, cuisine) in zip(cols, moods):
        with col:
            if st.button(f"{emoji}  {label}", key=f"mood_{cuisine}", use_container_width=True): st.session_state["cuisine"] = cuisine; set_page("Explore"); st.rerun()
    st.markdown('<h2 class="section-title">Popular near you</h2><p class="section-sub">Local favourites with reliable delivery.</p>', unsafe_allow_html=True)
    cols = st.columns(4)
    for col, r in zip(cols, read("restaurants")):
        with col: restaurant_card(r, f"home_{r['id']}")
    st.markdown('<h2 class="section-title">Why CraveArc?</h2>', unsafe_allow_html=True)
    cols = st.columns(3)
    for col, text in zip(cols, ["<b>🧭 Curated local food</b><br><span class='muted'>Only great restaurants, clearly presented.</span>", "<b>📍 Clear order updates</b><br><span class='muted'>Know exactly what happens next.</span>", "<b>✨ Checkout with clarity</b><br><span class='muted'>Every fee shown before you pay.</span>"]):
        with col: st.markdown(f'<div class="metric-card">{text}</div>', unsafe_allow_html=True)

def explore() -> None:
    st.markdown('<div class="eyebrow">Discover</div><h1 style="margin:.2rem 0">Find your next favourite</h1>', unsafe_allow_html=True)
    restaurants, foods = read("restaurants"), read("foods")
    a, b, c, d = st.columns([2.4, 1.4, 1.2, 1.2])
    with a: search = st.text_input("Search dishes or restaurants", value=st.session_state.pop("search", ""))
    with b: cuisine = st.selectbox("Cuisine", ["All"] + sorted({r["cuisine"] for r in restaurants}), index=0)
    with c: diet = st.selectbox("Diet", ["All", "Vegetarian", "Non-vegetarian"])
    with d: max_price = st.selectbox("Price", ["Any", "Under ₹300", "Under ₹400", "Under ₹500"])
    selected = st.session_state.selected_restaurant
    if selected:
        r = restaurant(selected)
        if r:
            st.markdown(f'<div class="restaurant-card"><div class="restaurant-emoji">{r["emoji"]}</div><h2>{r["name"]}</h2><span class="chip">★ {r["rating"]}</span><span class="chip dark">{r["cuisine"]} · {r["delivery_time"]}</span><p class="muted">{r["location"]} · Thoughtful plates, made fresh.</p></div>', unsafe_allow_html=True)
            if st.button("← All restaurants"): st.session_state.selected_restaurant = None; st.rerun()
            candidates = [x for x in foods if x["restaurant_id"] == selected]
        else: candidates = foods
    else: candidates = foods
    q = search.lower().strip(); price_limit = {"Any":999999, "Under ₹300":300, "Under ₹400":400, "Under ₹500":500}[max_price]
    allowed_restaurants = {r["id"] for r in restaurants if cuisine == "All" or r["cuisine"] == cuisine}
    candidates = [x for x in candidates if x["restaurant_id"] in allowed_restaurants and x["price"] <= price_limit and (diet == "All" or x["is_veg"] == (diet == "Vegetarian")) and (not q or q in x["name"].lower() or q in restaurant(x["restaurant_id"])["name"].lower())]
    if not candidates: st.info("No dishes match those filters. Try widening your search."); return
    st.markdown(f'<h2 class="section-title">{len(candidates)} delicious matches</h2>', unsafe_allow_html=True)
    for start in range(0, len(candidates), 3):
        cols = st.columns(3)
        for col, item in zip(cols, candidates[start:start+3]):
            with col: food_card(item, f"food_{item['id']}_{start}")

def summary_card(lines: list[dict], summary: dict) -> None:
    st.markdown('<div class="summary-card"><h3 style="margin:0">Bill details</h3>', unsafe_allow_html=True)
    rows = [("Item subtotal", summary["subtotal"]), ("Platform fee", summary["platform_fee"]), ("Delivery fee", summary["delivery_fee"]), ("Taxes", summary["tax"]), ("Discount", -summary["discount"])]
    for label, value in rows:
        st.markdown(f'<div style="display:flex;justify-content:space-between;margin:.55rem 0" class="muted"><span>{label}</span><b style="color:#122033">{money(value)}</b></div>', unsafe_allow_html=True)
    st.markdown(f'<hr style="border:0;border-top:1px solid #e8edf3"><div style="display:flex;justify-content:space-between;font-size:1.2rem"><b>To pay</b><b>{money(summary["total"])}</b></div></div>', unsafe_allow_html=True)

def cart_checkout() -> None:
    lines = cart_lines(st.session_state.cart.items, read("foods")); summary = totals(lines, st.session_state.cart.promo_code)
    st.markdown('<div class="eyebrow">Your order</div><h1 style="margin:.2rem 0 1rem">Cart & checkout</h1>', unsafe_allow_html=True)
    if not lines:
        st.info("Your cart is waiting for something delicious.")
        if st.button("Explore restaurants"): set_page("Explore"); st.rerun()
        return
    left, right = st.columns([1.5, .8])
    with left:
        st.markdown("### Your picks")
        for line in lines:
            a, b, c, d = st.columns([3, 1, 1, 1])
            with a: st.markdown(f"**{line['emoji']} {line['name']}**  \n<span class='muted'>{money(line['price'])} each</span>", unsafe_allow_html=True)
            with b:
                if st.button("−", key=f"minus_{line['id']}"):
                    st.session_state.cart.items[line["id"]] -= 1
                    if st.session_state.cart.items[line["id"]] <= 0: del st.session_state.cart.items[line["id"]]
                    st.rerun()
            with c: st.markdown(f"<div style='text-align:center;padding-top:.5rem'><b>{line['quantity']}</b></div>", unsafe_allow_html=True)
            with d:
                if st.button("+", key=f"plus_{line['id']}"): st.session_state.cart.items[line["id"]] += 1; st.rerun()
            st.caption(f"Line total: {money(line['line_total'])}")
        promo = st.text_input("Promo code", value=st.session_state.cart.promo_code, placeholder="Try WELCOME50, FLOW10 or FREEDEL")
        if st.button("Apply promo"):
            if promo.strip().upper() in PROMOS: st.session_state.cart.promo_code = promo.strip().upper(); st.success(PROMOS[promo.strip().upper()][1]); st.rerun()
            else: st.error("That promo code isn't available.")
    with right: summary_card(lines, summary)
    st.divider(); st.markdown("### Delivery details")
    c = customer(); addresses = c.get("addresses", [])
    with st.form("checkout"):
        st.caption("Confirm your details before placing a payment. We only attach these details to your own order.")
        name, phone = st.columns(2)
        name = name.text_input("Full name", value=c.get("name", ""), placeholder="Your name")
        phone = phone.text_input("Phone number", value=c.get("phone", ""), max_chars=10, placeholder="10-digit number")
        email = st.text_input("Email address", value=c.get("email", ""), placeholder="you@gmail.com")
        address = st.text_area("Delivery address", value=addresses[0]["address"] if addresses else "", placeholder="Flat / building, street, area, city")
        instructions = st.text_area("Delivery instructions (optional)", placeholder="Gate code, landmark, leave at reception…")
        payment = st.radio("Payment method", ["Cash on delivery", "UPI (demo)", "Credit / debit card (demo)", "Net banking (demo)"], horizontal=True)
        submitted = st.form_submit_button(f"Place order · {money(summary['total'])}", use_container_width=True)
    if submitted:
        if not name.strip(): st.error("Please enter your full name.")
        elif not valid_phone(phone): st.error("Phone number must contain exactly 10 digits.")
        elif not valid_email(email): st.error("Enter a valid email address, for example you@example.com.")
        elif not address.strip(): st.error("Please enter a delivery address.")
        else:
            c.update({"name": name.strip(), "phone": phone.strip(), "email": email.strip().lower(), "addresses": [{"label": "Home", "address": address.strip()}]}); upsert("customers", c)
            order = create_order(c["id"], st.session_state.cart.restaurant_id, lines, summary, address, instructions, payment)
            orders = read("orders"); orders.insert(0, order.to_dict()); write("orders", orders); st.session_state.cart.clear(); st.session_state.latest_receipt = order.id; st.session_state.toast = f"Order {order.id} is confirmed!"; set_page("Tracking"); st.rerun()

def tracking() -> None:
    orders = read("orders"); mine = [x for x in orders if x["customer_id"] == st.session_state.customer_id]
    st.markdown('<div class="eyebrow">Live delivery</div><h1 style="margin:.2rem 0 1rem">Track your order</h1>', unsafe_allow_html=True)
    if not mine: st.info("Place an order to see live updates here."); return
    order = st.selectbox("Select order", mine, format_func=lambda x: f"{x['id']} · {x['status']} · {money(x['total'])}")
    if order["id"] == st.session_state.get("latest_receipt"):
        st.success("Payment accepted and your receipt is ready.")
    r = restaurant(order["restaurant_id"]); status = order["status"]
    st.markdown(f'<div class="summary-card"><div style="display:flex;justify-content:space-between"><div><div class="eyebrow">{order["id"]}</div><h2 style="margin:.2rem 0">{r["emoji"]} {r["name"]}</h2><p class="muted">Delivery to {order["address"]}</p></div><div>{status_html(status)}</div></div>', unsafe_allow_html=True)
    current = STATUS_FLOW.index(status) if status in STATUS_FLOW else -1
    steps = ''.join(f'<div class="step {"active" if i <= current else ""} {"current" if i == current else ""}">{name}</div>' for i, name in enumerate(STATUS_FLOW))
    st.markdown(f'<div class="timeline">{steps}</div><p class="muted">{("Your rider is on the way!" if status == "Out for Delivery" else "Estimated delivery: " + str(order["delivery"]["estimated_minutes"]) + " minutes")}</p></div>', unsafe_allow_html=True)
    st.markdown("### Order items")
    for item in order["items"]: st.write(f"{item['quantity']} × {item['name']} — {money(item['line_total'])}")
    receipt_download(order, f"receipt_tracking_{order['id']}")

def orders_profile() -> None:
    c = customer(); mine = [x for x in read("orders") if x["customer_id"] == c["id"]]
    st.markdown('<div class="eyebrow">Your account</div><h1 style="margin:.2rem 0 1rem">Orders & profile</h1>', unsafe_allow_html=True)
    tab1, tab2 = st.tabs(["Order history", "Profile"])
    with tab1:
        if not mine: st.info("No past orders yet — your next favourite is out there.")
        for order in mine:
            r = restaurant(order["restaurant_id"])
            st.markdown(f'<div class="summary-card"><div style="display:flex;justify-content:space-between"><div><b>{r["emoji"]} {r["name"]}</b><br><span class="muted">{order["id"]} · {order["created_at"][:10]}</span></div><div>{status_html(order["status"])} <b style="margin-left:.5rem">{money(order["total"])}</b></div></div></div>', unsafe_allow_html=True)
            rcol, dcol = st.columns(2)
            with rcol:
                if st.button("Reorder", key=f"reorder_{order['id']}"):
                    st.session_state.cart.clear(); st.session_state.cart.restaurant_id = order["restaurant_id"]
                    st.session_state.cart.items = {x["food_id"]: x["quantity"] for x in order["items"] if food(x["food_id"])}; set_page("Cart & Checkout"); st.rerun()
            with dcol: receipt_download(order, f"receipt_history_{order['id']}")
    with tab2:
        with st.form("profile"):
            name = st.text_input("Name", c["name"]); phone = st.text_input("Phone", c.get("phone", ""), max_chars=10); email = st.text_input("Email", c.get("email", "")); address = st.text_area("Home address", c.get("addresses", [{}])[0].get("address", ""))
            if st.form_submit_button("Save profile"):
                if not name.strip(): st.error("Name is required.")
                elif not valid_phone(phone): st.error("Phone number must contain exactly 10 digits.")
                elif not valid_email(email): st.error("Enter a valid email address.")
                elif not address.strip(): st.error("A delivery address is required.")
                else:
                    c.update({"name":name.strip(), "phone":phone.strip(), "email":email.strip().lower(), "addresses":[{"label":"Home","address":address.strip()}]}); upsert("customers", c); st.success("Profile saved.")

def partner_dashboard() -> None:
    restaurants = read("restaurants"); r = st.selectbox("Manage restaurant", restaurants, format_func=lambda x: x["name"])
    foods = [x for x in read("foods") if x["restaurant_id"] == r["id"]]; orders = [x for x in read("orders") if x["restaurant_id"] == r["id"]]
    st.markdown(f'<div class="eyebrow">Partner studio</div><h1 style="margin:.2rem 0">{r["emoji"]} {r["name"]}</h1>', unsafe_allow_html=True)
    revenue = sum(x["total"] for x in orders if x["status"] != "Cancelled"); active = sum(x["status"] not in ["Delivered", "Cancelled"] for x in orders)
    for col, value, label in zip(st.columns(3), [len(orders), money(revenue), active], ["Total orders", "Revenue", "Active orders"]):
        with col: st.markdown(f'<div class="metric-card"><div class="metric-value">{value}</div><div class="metric-label">{label}</div></div>', unsafe_allow_html=True)
    tab1, tab2, tab3 = st.tabs(["Menu manager", "Incoming orders", "Performance"])
    with tab1:
        for item in foods:
            a,b,c,d = st.columns([4,1,1,1])
            with a: st.write(f"{item['emoji']} **{item['name']}** · {money(item['price'])}")
            with b: st.caption("Available" if item["available"] else "Paused")
            with c:
                if st.button("Toggle", key=f"toggle_{item['id']}"): item["available"] = not item["available"]; upsert("foods", item); st.rerun()
            with d:
                if st.button("Delete", key=f"del_{item['id']}"): delete("foods", item["id"]); st.rerun()
            with st.expander(f"Edit {item['name']}"):
                with st.form(f"edit_food_{item['id']}"):
                    edit_name, edit_price = st.columns([2, 1])
                    edit_name = edit_name.text_input("Dish name", value=item["name"])
                    edit_price = edit_price.number_input("Price", min_value=1.0, value=float(item["price"]), key=f"price_{item['id']}")
                    edit_description = st.text_input("Description", value=item.get("description", ""), key=f"desc_{item['id']}")
                    edit_image = st.text_input("Image URL (optional)", value=item.get("image_url", ""), key=f"image_{item['id']}", placeholder="https://…")
                    if st.form_submit_button("Save changes"):
                        if not edit_name.strip(): st.error("Dish name is required.")
                        else:
                            item.update({"name": edit_name.strip(), "price": edit_price, "description": edit_description.strip() or "Freshly prepared.", "image_url": edit_image.strip()})
                            upsert("foods", item); st.success("Menu item updated."); st.rerun()
        st.markdown("#### Add a menu item")
        with st.form("add_food", clear_on_submit=True):
            name, price, category = st.columns(3); name = name.text_input("Dish name"); price = price.number_input("Price", min_value=1.0, value=199.0); category = category.text_input("Category", value="Mains")
            desc = st.text_input("Short description"); image_url = st.text_input("Image URL (optional)", placeholder="https://…"); veg = st.checkbox("Vegetarian", value=True)
            if st.form_submit_button("Add item"):
                if not name.strip(): st.error("Dish name is required.")
                else: upsert("foods", FoodItem(id="f_"+uuid.uuid4().hex[:8], restaurant_id=r["id"], name=name.strip(), category=category.strip() or "Mains", price=price, description=desc.strip() or "Freshly prepared.", is_veg=veg, image_url=image_url.strip()).to_dict()); st.success("Menu item added."); st.rerun()
    with tab2:
        if not orders:
            st.info("Incoming orders will appear here as customers place them.")
        for order in orders:
            a, b, c = st.columns([3, 2, 2])
            with a: st.markdown(f"**{order['id']}**  \n{len(order['items'])} item(s) · {money(order['total'])}")
            with b: st.markdown(status_html(order["status"]), unsafe_allow_html=True)
            with c:
                choices = ["Placed", "Preparing", "Out for Delivery", "Delivered", "Cancelled"]
                next_status = st.selectbox("Status", choices, index=choices.index(order["status"]), key=f"partner_status_{order['id']}", label_visibility="collapsed")
                if next_status != order["status"]:
                    order["status"] = next_status; order["delivery"]["status"] = next_status; upsert("orders", order); st.rerun()
    with tab3:
        if orders:
            counts = Counter(item["name"] for o in orders for item in o["items"]); st.bar_chart(pd.DataFrame.from_dict(counts, orient="index", columns=["Orders"]))
        else: st.info("Performance charts will appear after your first order.")

def admin_dashboard() -> None:
    orders, restaurants, customers = read("orders"), read("restaurants"), read("customers")
    st.markdown('<div class="eyebrow">Operations centre</div><h1 style="margin:.2rem 0">Platform overview</h1>', unsafe_allow_html=True)
    values = [len(orders), len(restaurants), len(customers), money(sum(o["total"] for o in orders if o["status"] != "Cancelled"))]
    for col, value, label in zip(st.columns(4), values, ["Orders", "Restaurants", "Customers", "Gross sales"]):
        with col: st.markdown(f'<div class="metric-card"><div class="metric-value">{value}</div><div class="metric-label">{label}</div></div>', unsafe_allow_html=True)
    st.markdown("### Customer data export")
    export_rows = [{"Customer ID": c["id"], "Name": c["name"], "Email": c["email"], "Phone": c.get("phone", ""), "Address": "; ".join(a.get("address", "") for a in c.get("addresses", [])), "Registered": c.get("created_at", "")} for c in customers]
    export_df = pd.DataFrame(export_rows)
    csv_col, xlsx_col = st.columns(2)
    with csv_col: st.download_button("Download customer CSV", export_df.to_csv(index=False).encode("utf-8"), "cravearc_customers.csv", "text/csv", use_container_width=True)
    with xlsx_col:
        try:
            xlsx_buffer = io.BytesIO()
            with pd.ExcelWriter(xlsx_buffer, engine="openpyxl") as writer: export_df.to_excel(writer, index=False, sheet_name="Customers")
            st.download_button("Download customer Excel", xlsx_buffer.getvalue(), "cravearc_customers.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
        except ImportError:
            st.caption("Install requirements to enable Excel export. CSV is ready now.")
    st.markdown("### Recent orders")
    if not orders: st.info("No orders have been placed yet. Use Customer mode to place a demo order."); return
    for order in orders[:12]:
        r = restaurant(order["restaurant_id"]); a,b,c = st.columns([3,2,2])
        with a: st.markdown(f"**{order['id']}** · {r['name']}  \n<span class='muted'>{order['customer_id']} · {money(order['total'])}</span>", unsafe_allow_html=True)
        with b: st.markdown(status_html(order["status"]), unsafe_allow_html=True)
        with c:
            new_status = st.selectbox("Update", ["Placed", "Preparing", "Out for Delivery", "Delivered", "Cancelled"], index=["Placed", "Preparing", "Out for Delivery", "Delivered", "Cancelled"].index(order["status"]), key=f"status_{order['id']}", label_visibility="collapsed")
            if new_status != order["status"]:
                order["status"] = new_status; order["delivery"]["status"] = new_status; upsert("orders", order); st.rerun()

def sidebar() -> None:
    with st.sidebar:
        st.markdown('<div class="brand">Crave<span>Arc</span></div><p class="muted">Your neighbourhood food guide</p>', unsafe_allow_html=True)
        if st.session_state.role == "Customer":
            pages = ["Home", "Explore", "Cart & Checkout", "Tracking", "Orders & Profile"]
            with st.expander("Team sign in"):
                staff_code = st.text_input("Access code", type="password", key="staff_code")
                if st.button("Enter team workspace", use_container_width=True):
                    if staff_code == "ADMIN2026": st.session_state.role = "Administrator"; st.session_state.page = "Admin Dashboard"; st.rerun()
                    elif staff_code == "PARTNER2026": st.session_state.role = "Restaurant Partner"; st.session_state.page = "Partner Dashboard"; st.rerun()
                    else: st.error("That access code is not recognised.")
        elif st.session_state.role == "Restaurant Partner": pages = ["Partner Dashboard"]
        else: pages = ["Admin Dashboard"]
        current = st.session_state.page if st.session_state.page in pages else pages[0]
        picked = st.radio("Navigate", pages, index=pages.index(current), label_visibility="collapsed")
        st.session_state.page = picked
        if st.session_state.role != "Customer" and st.button("Return to customer app", use_container_width=True):
            st.session_state.role = "Customer"; st.session_state.page = "Home"; st.rerun()
        st.divider(); st.caption("Demo promos: WELCOME50 · FLOW10 · FREEDEL")

def main() -> None:
    init(); st.markdown(CSS, unsafe_allow_html=True); sidebar(); top(); notice()
    pages = {"Home":home, "Explore":explore, "Cart & Checkout":cart_checkout, "Tracking":tracking, "Orders & Profile":orders_profile, "Partner Dashboard":partner_dashboard, "Admin Dashboard":admin_dashboard}
    pages[st.session_state.page]()

if __name__ == "__main__": main()
