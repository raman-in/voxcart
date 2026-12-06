"""Mock retail catalogue with more products."""

from typing import Dict, List, Any, Optional
import uuid
from datetime import datetime, timedelta

PRODUCTS: Dict[str, Dict[str, Any]] = {
    "laptop-dev-1": {
        "id": "laptop-dev-1", "name": "DevBook Pro 14", "category": "laptop",
        "price": 64999.0, "currency": "INR",
        "specs": {"cpu": "Intel Core Ultra 7", "ram": "32GB", "storage": "1TB SSD", "display": "14\" OLED"},
        "description": "High-performance laptop for development.",
        "image": "https://picsum.photos/id/2/300/200"
    },
    "laptop-dev-2": {
        "id": "laptop-dev-2", "name": "CodeLite Air", "category": "laptop",
        "price": 52999.0, "currency": "INR",
        "specs": {"cpu": "AMD Ryzen 7", "ram": "16GB", "storage": "512GB SSD", "display": "13.3\" IPS"},
        "description": "Lightweight developer laptop with long battery.",
        "image": "https://picsum.photos/id/48/300/200"
    },
    "laptop-gaming-1": {
        "id": "laptop-gaming-1", "name": "GameForge RTX", "category": "laptop",
        "price": 89999.0, "currency": "INR",
        "specs": {"cpu": "Intel i7", "ram": "32GB", "storage": "1TB SSD", "gpu": "RTX 4060"},
        "description": "Gaming laptop with strong graphics.",
        "image": "https://picsum.photos/id/160/300/200"
    },
    "phone-cam-1": {
        "id": "phone-cam-1", "name": "PixelCam X", "category": "smartphone",
        "price": 28999.0, "currency": "INR",
        "specs": {"camera": "50MP + ultrawide", "battery": "5000mAh", "display": "6.7\" AMOLED"},
        "description": "Flagship camera phone.",
        "image": "https://picsum.photos/id/201/300/200"
    },
    "phone-budget-1": {
        "id": "phone-budget-1", "name": "ValuePhone 5G", "category": "smartphone",
        "price": 18999.0, "currency": "INR",
        "specs": {"camera": "50MP", "battery": "6000mAh", "display": "6.6\" LCD"},
        "description": "Affordable 5G phone with strong battery.",
        "image": "https://picsum.photos/id/106/300/200"
    },
    "phone-flagship-1": {
        "id": "phone-flagship-1", "name": "UltraOne Pro", "category": "smartphone",
        "price": 54999.0, "currency": "INR",
        "specs": {"camera": "200MP", "battery": "5000mAh", "display": "6.8\" 120Hz"},
        "description": "Premium flagship smartphone.",
        "image": "https://picsum.photos/id/3/300/200"
    },
    "headphones-1": {
        "id": "headphones-1", "name": "SoundPro ANC", "category": "headphones",
        "price": 7999.0, "currency": "INR",
        "specs": {"type": "Over-ear", "anc": "Yes", "battery": "40 hours"},
        "description": "Premium noise-cancelling headphones.",
        "image": "https://picsum.photos/id/1080/300/200"
    },
    "headphones-2": {
        "id": "headphones-2", "name": "BassBuds Wireless", "category": "headphones",
        "price": 2499.0, "currency": "INR",
        "specs": {"type": "In-ear", "anc": "No", "battery": "20 hours"},
        "description": "Affordable wireless earbuds.",
        "image": "https://picsum.photos/id/367/300/200"
    },
    "tablet-1": {
        "id": "tablet-1", "name": "NoteTab 11", "category": "tablet",
        "price": 24999.0, "currency": "INR",
        "specs": {"display": "11\" LCD", "storage": "128GB", "battery": "12 hours"},
        "description": "Versatile tablet for notes and media.",
        "image": "https://picsum.photos/id/119/300/200"
    },
    "smartwatch-1": {
        "id": "smartwatch-1", "name": "FitWatch Active", "category": "smartwatch",
        "price": 8999.0, "currency": "INR",
        "specs": {"display": "1.4\" AMOLED", "battery": "7 days", "sensors": "HR, SpO2"},
        "description": "Fitness smartwatch with long battery.",
        "image": "https://picsum.photos/id/175/300/200"
    }
}

INVENTORY = {pid: {"branch-1": 5, "branch-2": 3} for pid in PRODUCTS}
LOCATIONS = {pid: {"branch-1": f"Aisle {i%5+1}, Shelf {chr(65+i%4)}"} for i, pid in enumerate(PRODUCTS)}
OFFERS = {
    "laptop": [{"description": "₹3000 off on selected laptops"}],
    "smartphone": [{"description": "Exchange bonus up to ₹8000"}],
    "headphones": [{"description": "10% off on headphones"}],
}
RESERVATIONS: List[Dict[str, Any]] = []

def search_products(category: Optional[str] = None, budget_max: Optional[float] = None, priority_feature: Optional[str] = None) -> List[Dict[str, Any]]:
    cat = (category or "").lower().strip()
    aliases = {"laptops": "laptop", "phones": "smartphone", "phone": "smartphone", "headset": "headphones", "earphones": "headphones"}
    cat = aliases.get(cat, cat)
    results = []
    for p in PRODUCTS.values():
        if cat and p["category"] != cat:
            continue
        if budget_max and p["price"] > budget_max * 1.1:
            continue
        results.append(p)
    results.sort(key=lambda x: x["price"])
    return results[:6]

def get_product(product_id: str) -> Optional[Dict[str, Any]]:
    return PRODUCTS.get(product_id)

def check_inventory(product_id: str, branch_id: str = "branch-1") -> Dict[str, Any]:
    qty = INVENTORY.get(product_id, {}).get(branch_id, 0)
    return {"product_id": product_id, "branch_id": branch_id, "in_stock": qty > 0, "quantity": qty}

def get_location(product_id: str, branch_id: str = "branch-1") -> Dict[str, Any]:
    return {"product_id": product_id, "location": LOCATIONS.get(product_id, {}).get(branch_id, "Ask staff")}

def get_offers(category: str) -> List[Dict[str, Any]]:
    return OFFERS.get(category.lower(), [])

def create_reservation(product_id: str, customer_name: str, branch_id: str = "branch-1") -> Dict[str, Any]:
    inv = check_inventory(product_id, branch_id)
    if not inv["in_stock"]:
        return {"success": False, "error": "Out of stock"}
    if product_id in INVENTORY and branch_id in INVENTORY[product_id]:
        INVENTORY[product_id][branch_id] -= 1
    ref = f"RES-{uuid.uuid4().hex[:6].upper()}"
    res = {
        "reference": ref,
        "product_id": product_id,
        "product_name": PRODUCTS.get(product_id, {}).get("name"),
        "customer_name": customer_name,
        "branch_id": branch_id,
        "status": "held",
        "expires_in": "2 hours"
    }
    RESERVATIONS.append(res)
    return {"success": True, "reservation": res}
