"""Small JSON persistence layer with starter records and safe writes."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).parent / "data"
FILES = {"restaurants": "restaurants.json", "foods": "foods.json", "customers": "customers.json", "orders": "orders.json"}

SEED: dict[str, list[dict[str, Any]]] = {
    "restaurants": [
        {"id":"r1","name":"Spice Route","cuisine":"North Indian","location":"MG Road","rating":4.7,"delivery_time":"25-30 min","emoji":"🍛","owner_id":"owner_1","active":True},
        {"id":"r2","name":"Bowl & Beyond","cuisine":"Healthy","location":"Indiranagar","rating":4.6,"delivery_time":"20-25 min","emoji":"🥗","owner_id":"owner_1","active":True},
        {"id":"r3","name":"Napoli Street","cuisine":"Italian","location":"Koramangala","rating":4.5,"delivery_time":"30-35 min","emoji":"🍕","owner_id":"owner_2","active":True},
        {"id":"r4","name":"Wok This Way","cuisine":"Asian","location":"HSR Layout","rating":4.4,"delivery_time":"25-30 min","emoji":"🥢","owner_id":"owner_2","active":True},
    ],
    "foods": [
        {"id":"f1","restaurant_id":"r1","name":"Butter Paneer Masala","category":"Mains","price":289,"description":"Silky tomato gravy, paneer, buttery finish.","is_veg":True,"available":True,"emoji":"🧀","popular":True},
        {"id":"f2","restaurant_id":"r1","name":"Smoky Chicken Tikka","category":"Starters","price":329,"description":"Char-grilled chicken with mint chutney.","is_veg":False,"available":True,"emoji":"🍢","popular":True},
        {"id":"f3","restaurant_id":"r1","name":"Garlic Naan","category":"Breads","price":69,"description":"Soft tandoor bread with roasted garlic.","is_veg":True,"available":True,"emoji":"🫓","popular":False},
        {"id":"f4","restaurant_id":"r2","name":"Rainbow Buddha Bowl","category":"Bowls","price":349,"description":"Grains, greens, roasted veg and tahini.","is_veg":True,"available":True,"emoji":"🥗","popular":True},
        {"id":"f5","restaurant_id":"r2","name":"Protein Power Bowl","category":"Bowls","price":389,"description":"Chicken, quinoa, avocado and spicy dressing.","is_veg":False,"available":True,"emoji":"🥙","popular":False},
        {"id":"f6","restaurant_id":"r3","name":"Truffle Mushroom Pizza","category":"Pizza","price":449,"description":"Wood-fired, mozzarella, mushrooms, truffle oil.","is_veg":True,"available":True,"emoji":"🍕","popular":True},
        {"id":"f7","restaurant_id":"r3","name":"Penne Arrabbiata","category":"Pasta","price":319,"description":"Penne in a bright, fiery tomato sauce.","is_veg":True,"available":True,"emoji":"🍝","popular":False},
        {"id":"f8","restaurant_id":"r4","name":"Chilli Garlic Noodles","category":"Noodles","price":269,"description":"Wok-tossed noodles with vegetables.","is_veg":True,"available":True,"emoji":"🍜","popular":True},
        {"id":"f9","restaurant_id":"r4","name":"Korean Fried Chicken","category":"Starters","price":359,"description":"Crispy chicken in gochujang glaze.","is_veg":False,"available":False,"emoji":"🍗","popular":False},
    ],
    "customers": [{"id":"customer_demo","name":"Priya Sharma","email":"priya@gmail.com","phone":"9876543210","addresses":[{"label":"Home","address":"42, Green Park, Indiranagar, Bengaluru"}],"created_at":"2026-08-20T10:00:00"}],
    "orders": [],
}

def ensure_data() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    for key, filename in FILES.items():
        path = DATA_DIR / filename
        if not path.exists(): write(key, SEED[key])

def read(key: str) -> list[dict[str, Any]]:
    ensure_data(); path = DATA_DIR / FILES[key]
    try:
        with path.open(encoding="utf-8") as f: value = json.load(f)
        return value if isinstance(value, list) else SEED[key]
    except (OSError, json.JSONDecodeError): return SEED[key].copy()

def write(key: str, value: list[dict[str, Any]]) -> None:
    DATA_DIR.mkdir(exist_ok=True); path = DATA_DIR / FILES[key]; tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f: json.dump(value, f, indent=2, ensure_ascii=False)
    tmp.replace(path)

def upsert(key: str, item: dict[str, Any]) -> None:
    values = read(key); index = next((i for i, x in enumerate(values) if x["id"] == item["id"]), None)
    if index is None: values.append(item)
    else: values[index] = item
    write(key, values)

def delete(key: str, item_id: str) -> None:
    write(key, [item for item in read(key) if item["id"] != item_id])
