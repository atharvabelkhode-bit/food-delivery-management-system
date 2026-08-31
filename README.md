# CraveArc - Food Delivery Management System

A responsive Streamlit demonstration of a food-delivery platform for customers, restaurant partners, and administrators. It uses JSON files for local persistence and starts with curated demo restaurants and menu items.

## Run locally

```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
streamlit run app.py
```

## What to explore

- **Customer:** browse food, add items, apply `WELCOME50`, `FLOW10`, or `FREEDEL`, choose a demo payment method, place an order, and track it.
- **Restaurant Partner:** sign in with `PARTNER2026` to add, edit, pause, or remove menu items, attach image URLs, and update incoming order statuses.
- **Administrator:** sign in with `ADMIN2026` to view platform metrics, update delivery states, and export customer data as CSV or Excel.

All data is automatically seeded in `data/` on the first run. Delete the JSON files in that folder to reset the local demo data.
