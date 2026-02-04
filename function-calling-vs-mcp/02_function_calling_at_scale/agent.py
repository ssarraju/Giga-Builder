"""
Stage 2: Function Calling at Scale — Feel the Pain

Same approach as Stage 1, but now with 18 tools across 5 integrations.

Run it and notice:
  1. The tool definitions alone are ~400 lines. Every schema is hand-written.
  2. The execute_tool dispatcher is a growing switch statement.
  3. Every integration (inventory, CRM, email, slack, analytics) is hardcoded.
     Adding a 6th means editing this file.
  4. Check the "Tool schema size" output. That's how many tokens you're burning
     on tool definitions BEFORE the user says anything.

Run: python agent.py
"""

import json
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI()
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

# ── Integration 1: Inventory (3 tools) ──────────────────────────────

INVENTORY_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "check_inventory",
            "description": "Check stock level for a product",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "string"},
                },
                "required": ["product_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_products",
            "description": "List all products in inventory",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_stock",
            "description": "Update stock quantity for a product",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {"type": "string"},
                    "quantity_change": {
                        "type": "integer",
                        "description": "Positive to add, negative to remove",
                    },
                },
                "required": ["product_id", "quantity_change"],
            },
        },
    },
]

# ── Integration 2: CRM (4 tools) ────────────────────────────────────

CRM_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_customer",
            "description": "Look up customer by ID",
            "parameters": {
                "type": "object",
                "properties": {"customer_id": {"type": "string"}},
                "required": ["customer_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_customers",
            "description": "Search customers by name or email",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "field": {"type": "string", "enum": ["name", "email"]},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_customer",
            "description": "Create a new customer record",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "email": {"type": "string"},
                    "tier": {
                        "type": "string",
                        "enum": ["bronze", "silver", "gold", "platinum"],
                    },
                },
                "required": ["name", "email"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_customer_tier",
            "description": "Change a customer's loyalty tier",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string"},
                    "new_tier": {
                        "type": "string",
                        "enum": ["bronze", "silver", "gold", "platinum"],
                    },
                },
                "required": ["customer_id", "new_tier"],
            },
        },
    },
]

# ── Integration 3: Orders (3 tools) ─────────────────────────────────

ORDER_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "create_order",
            "description": "Place a new order",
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
    {
        "type": "function",
        "function": {
            "name": "get_order",
            "description": "Get order details by order ID",
            "parameters": {
                "type": "object",
                "properties": {"order_id": {"type": "string"}},
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_order",
            "description": "Cancel an existing order",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["order_id"],
            },
        },
    },
]

# ── Integration 4: Email (3 tools) ──────────────────────────────────

EMAIL_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Send an email to a recipient",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {"type": "string"},
                    "subject": {"type": "string"},
                    "body": {"type": "string"},
                },
                "required": ["to", "subject", "body"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_order_confirmation",
            "description": "Send order confirmation email to customer",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"},
                    "customer_email": {"type": "string"},
                },
                "required": ["order_id", "customer_email"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_shipping_notification",
            "description": "Notify customer that order has shipped",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"},
                    "tracking_number": {"type": "string"},
                    "customer_email": {"type": "string"},
                },
                "required": ["order_id", "tracking_number", "customer_email"],
            },
        },
    },
]

# ── Integration 5: Slack (3 tools) ──────────────────────────────────

SLACK_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "send_slack_message",
            "description": "Send a message to a Slack channel",
            "parameters": {
                "type": "object",
                "properties": {
                    "channel": {"type": "string"},
                    "message": {"type": "string"},
                },
                "required": ["channel", "message"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_slack_dm",
            "description": "Send a direct message to a Slack user",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_id": {"type": "string"},
                    "message": {"type": "string"},
                },
                "required": ["user_id", "message"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_slack_thread",
            "description": "Start a new thread in a Slack channel",
            "parameters": {
                "type": "object",
                "properties": {
                    "channel": {"type": "string"},
                    "message": {"type": "string"},
                    "thread_name": {"type": "string"},
                },
                "required": ["channel", "message"],
            },
        },
    },
]

# ── Integration 6: Analytics (2 tools) ──────────────────────────────

ANALYTICS_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "log_event",
            "description": "Log an analytics event",
            "parameters": {
                "type": "object",
                "properties": {
                    "event_name": {"type": "string"},
                    "properties": {
                        "type": "object",
                        "description": "Key-value pairs for event properties",
                    },
                },
                "required": ["event_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_metrics",
            "description": "Get metrics for a time period",
            "parameters": {
                "type": "object",
                "properties": {
                    "metric_name": {
                        "type": "string",
                        "enum": [
                            "orders_count",
                            "revenue",
                            "avg_order_value",
                            "customer_count",
                        ],
                    },
                    "period": {
                        "type": "string",
                        "enum": ["today", "week", "month", "quarter"],
                    },
                },
                "required": ["metric_name", "period"],
            },
        },
    },
]


# ── ALL tools combined ───────────────────────────────────────────────
# Look at this. 18 tool definitions. Every schema hand-written.
# Want to add a 7th integration? Add another block above,
# another set of implementations below, and update the dispatcher.

ALL_TOOLS = (
    INVENTORY_TOOLS
    + CRM_TOOLS
    + ORDER_TOOLS
    + EMAIL_TOOLS
    + SLACK_TOOLS
    + ANALYTICS_TOOLS
)

# ── Tool implementations (all bespoke, all coupled) ─────────────────

PRODUCTS = {
    "LAPTOP-001": {"name": "ThinkPad X1", "price": 1299.99, "stock": 45},
    "MOUSE-001": {"name": "MX Master 3S", "price": 99.99, "stock": 200},
    "KEYBOARD-001": {"name": "HHKB Professional", "price": 249.99, "stock": 75},
}

CUSTOMERS = {
    "CUST-001": {"name": "Acme Corp", "email": "orders@acme.com", "tier": "gold"},
    "CUST-002": {"name": "Globex Inc", "email": "info@globex.com", "tier": "silver"},
}


def execute_tool(name: str, arguments: str) -> str:
    """
    The dispatcher. This grows linearly with every tool you add.
    At 18 tools, it's already unwieldy. At 50, it's unmaintainable.
    """
    args = json.loads(arguments)

    # Inventory
    if name == "check_inventory":
        p = PRODUCTS.get(args["product_id"])
        return json.dumps(p or {"error": "not found"})
    elif name == "list_products":
        return json.dumps(
            [{"id": k, **v} for k, v in PRODUCTS.items()]
        )
    elif name == "update_stock":
        p = PRODUCTS.get(args["product_id"])
        if p:
            p["stock"] += args["quantity_change"]
            return json.dumps({"product_id": args["product_id"], "new_stock": p["stock"]})
        return json.dumps({"error": "not found"})

    # CRM
    elif name == "get_customer":
        c = CUSTOMERS.get(args["customer_id"])
        return json.dumps(c or {"error": "not found"})
    elif name == "search_customers":
        field = args.get("field", "name")
        matches = [
            {"id": k, **v}
            for k, v in CUSTOMERS.items()
            if args["query"].lower() in v.get(field, "").lower()
        ]
        return json.dumps(matches)
    elif name == "create_customer":
        cid = f"CUST-{len(CUSTOMERS) + 1:03d}"
        CUSTOMERS[cid] = {
            "name": args["name"],
            "email": args["email"],
            "tier": args.get("tier", "bronze"),
        }
        return json.dumps({"customer_id": cid, **CUSTOMERS[cid]})
    elif name == "update_customer_tier":
        c = CUSTOMERS.get(args["customer_id"])
        if c:
            c["tier"] = args["new_tier"]
            return json.dumps({"updated": True})
        return json.dumps({"error": "not found"})

    # Orders
    elif name == "create_order":
        total = sum(
            PRODUCTS.get(i["product_id"], {}).get("price", 0) * i["quantity"]
            for i in args["items"]
        )
        return json.dumps(
            {"order_id": "ORD-0001", "total": round(total, 2), "status": "confirmed"}
        )
    elif name == "get_order":
        return json.dumps(
            {"order_id": args["order_id"], "status": "confirmed", "total": 2849.97}
        )
    elif name == "cancel_order":
        return json.dumps({"order_id": args["order_id"], "status": "cancelled"})

    # Email
    elif name == "send_email":
        return json.dumps({"sent": True, "to": args["to"]})
    elif name == "send_order_confirmation":
        return json.dumps({"sent": True, "order_id": args["order_id"]})
    elif name == "send_shipping_notification":
        return json.dumps({"sent": True, "tracking": args["tracking_number"]})

    # Slack
    elif name == "send_slack_message":
        return json.dumps({"sent": True, "channel": args["channel"]})
    elif name == "send_slack_dm":
        return json.dumps({"sent": True, "user_id": args["user_id"]})
    elif name == "create_slack_thread":
        return json.dumps({"thread_id": "T-001", "channel": args["channel"]})

    # Analytics
    elif name == "log_event":
        return json.dumps({"logged": True, "event": args["event_name"]})
    elif name == "get_metrics":
        return json.dumps(
            {"metric": args["metric_name"], "period": args["period"], "value": 42}
        )

    return json.dumps({"error": f"Unknown tool: {name}"})


# ── Agent loop ───────────────────────────────────────────────────────


def run():
    user_msg = (
        "Look up customer CUST-001, check inventory for LAPTOP-001, "
        "create an order for 2 laptops, send a confirmation email, "
        "and post an update to the #orders Slack channel."
    )

    schema_json = json.dumps(ALL_TOOLS)

    print(f"User: {user_msg}\n")
    print(f"{'─' * 60}")
    print(f"Tools loaded:       {len(ALL_TOOLS)}")
    print(f"Integrations:       6 (inventory, CRM, orders, email, slack, analytics)")
    print(f"Tool schema size:   {len(schema_json):,} chars (~{len(schema_json) // 4:,} tokens)")
    print(f"Dispatcher cases:   {len(ALL_TOOLS)} if/elif branches")
    print(f"{'─' * 60}")
    print()
    print("⚠  Notice: every integration is hand-wired into this file.")
    print("   Adding a 7th means more tool definitions, more implementations,")
    print("   more dispatcher branches. All in one file. All tightly coupled.")
    print()

    messages = [
        {
            "role": "system",
            "content": (
                "You are an order processing agent. You can manage inventory, "
                "customers, orders, send emails, post to Slack, and log analytics. "
                "Be concise."
            ),
        },
        {"role": "user", "content": user_msg},
    ]

    step = 0
    while True:
        response = client.chat.completions.create(
            model=MODEL, messages=messages, tools=ALL_TOOLS
        )
        msg = response.choices[0].message
        messages.append(msg)

        if not msg.tool_calls:
            print(f"\nAgent: {msg.content}")
            break

        for call in msg.tool_calls:
            step += 1
            print(f"  [{step}] {call.function.name}({call.function.arguments})")
            result = execute_tool(call.function.name, call.function.arguments)
            print(f"      → {result}")
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": result}
            )

    total_chars = sum(len(json.dumps(m, default=str)) for m in messages)
    print(f"\n{'─' * 60}")
    print(f"Total conversation size: {total_chars:,} chars (~{total_chars // 4:,} tokens)")
    print(f"Tool schemas alone:      {len(schema_json):,} chars (~{len(schema_json) // 4:,} tokens)")
    print(f"Schema overhead:         {len(schema_json) * 100 // total_chars}% of total context")


if __name__ == "__main__":
    run()
