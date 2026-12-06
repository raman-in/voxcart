"""Tool definitions and execution for VoxCart."""

from typing import Any, Dict, List
from mock_db import (
    search_products, get_product, check_inventory,
    get_location, get_offers, create_reservation, PRODUCTS, RESERVATIONS
)

TOOL_DECLARATIONS = [
    {
        "name": "search_products",
        "description": "Search products by category. If the user asks what products are available in general, call this with category empty or 'all'.",
        "parameters": {
            "type": "object",
            "properties": {
                "category": {"type": "string", "description": "Product category e.g. laptop, smartphone, headphones, tablet, smartwatch. Use empty or 'all' for everything."},
                "budget_max": {"type": "number", "description": "Optional maximum budget in INR"},
                "priority_feature": {"type": "string", "description": "Optional feature preference"}
            },
            "required": []
        }
    },
    {
        "name": "compare_products",
        "description": "Compare two or more products by id",
        "parameters": {
            "type": "object",
            "properties": {
                "product_ids": {"type": "array", "items": {"type": "string"}}
            },
            "required": ["product_ids"]
        }
    },
    {
        "name": "check_store_inventory",
        "description": "Check stock of a product at a branch",
        "parameters": {
            "type": "object",
            "properties": {
                "product_id": {"type": "string"},
                "branch_id": {"type": "string"}
            },
            "required": ["product_id"]
        }
    },
    {
        "name": "get_product_location",
        "description": "Get aisle and shelf location of a product",
        "parameters": {
            "type": "object",
            "properties": {
                "product_id": {"type": "string"},
                "branch_id": {"type": "string"}
            },
            "required": ["product_id"]
        }
    },
    {
        "name": "get_store_offers",
        "description": "Get current offers for a category",
        "parameters": {
            "type": "object",
            "properties": {
                "category": {"type": "string"}
            },
            "required": ["category"]
        }
    },
    {
        "name": "reserve_product",
        "description": "Place a hold/reservation for a product. Always ask the user for their name before calling this tool. Do not call this tool without a customer_name.",
        "parameters": {
            "type": "object",
            "properties": {
                "product_id": {"type": "string"},
                "customer_name": {"type": "string", "description": "Required. Full name of the customer."},
                "branch_id": {"type": "string"}
            },
            "required": ["product_id", "customer_name"]
        }
    }
]

def execute_tool(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    try:
        if name == "search_products":
            cat = args.get("category") or ""
            if cat.lower() in ("", "all", "everything", "products", "store"):
                cats = sorted(set(p["category"] for p in PRODUCTS.values()))
                samples = []
                for c in cats:
                    items = [p for p in PRODUCTS.values() if p["category"] == c][:2]
                    samples.extend(items)
                return {
                    "categories": cats,
                    "products": samples,
                    "message": f"We have {', '.join(cats)}. Here are some options."
                }
            products = search_products(
                category=cat,
                budget_max=args.get("budget_max"),
                priority_feature=args.get("priority_feature")
            )
            return {"products": products, "count": len(products)}

        elif name == "compare_products":
            ids = args.get("product_ids", [])
            items = [get_product(i) for i in ids if get_product(i)]
            return {"products": items}

        elif name == "check_store_inventory":
            return check_inventory(args["product_id"], args.get("branch_id", "branch-1"))

        elif name == "get_product_location":
            return get_location(args["product_id"], args.get("branch_id", "branch-1"))

        elif name == "get_store_offers":
            return {"offers": get_offers(args["category"])}

        elif name == "reserve_product":
            product_id = args.get("product_id")
            customer_name = (args.get("customer_name") or "").strip()
            if not customer_name:
                return {"success": False, "error": "Customer name is required. Please ask the user for their name first."}

            # Prevent duplicate active reservations for the same product + name
            for r in RESERVATIONS:
                if r.get("product_id") == product_id and r.get("customer_name", "").lower() == customer_name.lower() and r.get("status") == "held":
                    return {
                        "success": False,
                        "error": "Already reserved",
                        "existing": r,
                        "message": f"This product is already reserved for {customer_name} (Ref: {r.get('reference')})."
                    }

            return create_reservation(product_id, customer_name, args.get("branch_id", "branch-1"))

        else:
            return {"error": f"Unknown tool {name}"}
    except Exception as e:
        return {"error": str(e)}
