"""
Stage 1: Function Calling — The Simple Case

3 tools. Everything is clean. You define the tools, you execute them.
This is where function calling shines.

Run: python agent.py
"""

import json
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI()
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

# ── Tool definitions (sent to the LLM) ──────────────────────────────

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "check_inventory",
            "description": "Check stock level for a product",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "string", "description": "Product ID to check"}
                },
                "required": ["product_id"],
            },
        },
    },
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
            "name": "create_order",
            "description": "Place an order for a customer",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string"},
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
                "required": ["customer_id", "items"],
            },
        },
    },
]

# ── Tool implementations ─────────────────────────────────────────────

PRODUCTS = {
    "LAPTOP-001": {"name": "ThinkPad X1", "price": 1299.99, "stock": 45},
    "MOUSE-001": {"name": "MX Master 3S", "price": 99.99, "stock": 200},
    "KEYBOARD-001": {"name": "HHKB Professional", "price": 249.99, "stock": 75},
}

DISCOUNT_RATES = {"bronze": 0.05, "silver": 0.10, "gold": 0.15, "platinum": 0.20}


def check_inventory(product_id: str) -> dict:
    product = PRODUCTS.get(product_id)
    if not product:
        return {"error": f"Product {product_id} not found"}
    return {"product_id": product_id, **product}


def calculate_discount(customer_tier: str, order_total: float) -> dict:
    rate = DISCOUNT_RATES.get(customer_tier, 0)
    discount = round(order_total * rate, 2)
    return {
        "tier": customer_tier,
        "rate": f"{int(rate * 100)}%",
        "discount": discount,
        "final_total": round(order_total - discount, 2),
    }


def create_order(customer_id: str, items: list[dict]) -> dict:
    total = 0
    for item in items:
        product = PRODUCTS.get(item["product_id"])
        if not product:
            return {"error": f"Product {item['product_id']} not found"}
        total += product["price"] * item["quantity"]
    return {
        "order_id": "ORD-0001",
        "customer_id": customer_id,
        "total": round(total, 2),
        "status": "confirmed",
    }


EXECUTORS = {
    "check_inventory": check_inventory,
    "calculate_discount": calculate_discount,
    "create_order": create_order,
}


def execute_tool(name: str, arguments: str) -> str:
    func = EXECUTORS.get(name)
    if not func:
        return json.dumps({"error": f"Unknown tool: {name}"})
    return json.dumps(func(**json.loads(arguments)))


# ── Agent loop ───────────────────────────────────────────────────────


def run():
    user_msg = (
        "Check if LAPTOP-001 is in stock, then create an order for customer "
        "CUST-001 for 2 laptops. Apply a gold tier discount."
    )

    print(f"User: {user_msg}\n")
    print(f"Tools loaded: {len(TOOLS)}")
    print(f"Tool schema size: ~{len(json.dumps(TOOLS))} chars\n")

    messages = [
        {"role": "system", "content": "You are an order processing agent. Be concise."},
        {"role": "user", "content": user_msg},
    ]

    while True:
        response = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOLS
        )
        msg = response.choices[0].message
        messages.append(msg)

        if not msg.tool_calls:
            print(f"\nAgent: {msg.content}")
            break

        for call in msg.tool_calls:
            print(f"  → {call.function.name}({call.function.arguments})")
            result = execute_tool(call.function.name, call.function.arguments)
            print(f"    {result}")
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": result}
            )


if __name__ == "__main__":
    run()
