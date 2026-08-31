"""Domain models for FoodFlow."""
from __future__ import annotations
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


@dataclass
class Customer:
    id: str
    name: str
    email: str
    phone: str = ""
    addresses: list[dict[str, str]] = field(default_factory=list)
    created_at: str = field(default_factory=now)

    def to_dict(self) -> dict[str, Any]: return asdict(self)


@dataclass
class Restaurant:
    id: str
    name: str
    cuisine: str
    location: str
    rating: float
    delivery_time: str
    emoji: str
    owner_id: str = "owner_1"
    active: bool = True

    def to_dict(self) -> dict[str, Any]: return asdict(self)


@dataclass
class FoodItem:
    id: str
    restaurant_id: str
    name: str
    category: str
    price: float
    description: str
    is_veg: bool
    available: bool = True
    emoji: str = "🍽️"
    popular: bool = False
    image_url: str = ""

    def to_dict(self) -> dict[str, Any]: return asdict(self)


@dataclass
class Cart:
    items: dict[str, int] = field(default_factory=dict)
    restaurant_id: str | None = None
    promo_code: str = ""

    def clear(self) -> None:
        self.items, self.restaurant_id, self.promo_code = {}, None, ""


@dataclass
class Delivery:
    partner_name: str = "Aarav"
    status: str = "Placed"
    estimated_minutes: int = 32

    def to_dict(self) -> dict[str, Any]: return asdict(self)


@dataclass
class Order:
    id: str
    customer_id: str
    restaurant_id: str
    items: list[dict[str, Any]]
    subtotal: float
    platform_fee: float
    delivery_fee: float
    tax: float
    discount: float
    total: float
    status: str = "Placed"
    address: str = ""
    instructions: str = ""
    payment_method: str = "Cash on delivery"
    delivery: dict[str, Any] = field(default_factory=lambda: Delivery().to_dict())
    created_at: str = field(default_factory=now)

    def to_dict(self) -> dict[str, Any]: return asdict(self)
