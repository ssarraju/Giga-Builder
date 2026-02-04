"""
Custom tools via function calling.
Business logic that only THIS agent needs. No protocol, no server.
"""

import json

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "calculate_discount",
            "description": "Calculate discount based on customer tier and order total",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_tier": {
                        "type": "string",
                        "enum": ["bronze", "silver", "gold", "platinum"],
                    },
                    "order_total": {"type": "number"},
                },
                "required": ["customer_tier", "order_total"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "validate_order",
            "description": "Validate order against business rules (quantity limits, item count)",
            "parameters": {
                "type": "object",
                "properties": {
                    "items": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "product_id": {"type": "string"},
                                "quantity": {"type": "integer"},
                            },
                        },
                    },
                },
                "required": ["items"],
            },
        },
    },
]

DISCOUNT_RATES = {"bronze": 0.05, "silver": 0.10, "gold": 0.15, "platinum": 0.20}


def calculate_discount(customer_tier: str, order_total: float) -> dict:
    rate = DISCOUNT_RATES.get(customer_tier, 0)
    discount = round(order_total * rate, 2)
    return {
        "tier": customer_tier,
        "rate": f"{int(rate * 100)}%",
        "discount": discount,
        "final_total": round(order_total - discount, 2),
    }


def validate_order(items: list[dict]) -> dict:
    errors = []
    if len(items) > 20:
        errors.append(f"Too many items. Max 20, got {len(items)}.")
    for item in items:
        qty = item.get("quantity", 0)
        if qty > 100:
            errors.append(f"{item['product_id']}: quantity {qty} exceeds max 100.")
        if qty <= 0:
            errors.append(f"{item['product_id']}: quantity must be positive.")
    return {"valid": len(errors) == 0, "errors": errors, "item_count": len(items)}


EXECUTORS = {
    "calculate_discount": calculate_discount,
    "validate_order": validate_order,
}


def execute(name: str, arguments: str) -> str:
    func = EXECUTORS.get(name)
    if not func:
        return json.dumps({"error": f"Unknown tool: {name}"})
    return json.dumps(func(**json.loads(arguments)))
