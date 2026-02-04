"""
Stage 3: MCP Server — Same Tools, Standardized

The same inventory + order tools from Stage 1, but now served via MCP.
Any agent can discover and use these without hardcoding schemas.

Run: python server.py (or let agent.py start it automatically)
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Inventory Service")

PRODUCTS = {
    "LAPTOP-001": {"name": "ThinkPad X1", "price": 1299.99, "stock": 45},
    "MOUSE-001": {"name": "MX Master 3S", "price": 99.99, "stock": 200},
    "KEYBOARD-001": {"name": "HHKB Professional", "price": 249.99, "stock": 75},
}

DISCOUNT_RATES = {"bronze": 0.05, "silver": 0.10, "gold": 0.15, "platinum": 0.20}


@mcp.tool()
def check_inventory(product_id: str) -> dict:
    """Check stock level for a product."""
    product = PRODUCTS.get(product_id)
    if not product:
        return {"error": f"Product {product_id} not found"}
    return {"product_id": product_id, **product}


@mcp.tool()
def calculate_discount(customer_tier: str, order_total: float) -> dict:
    """Calculate discount based on customer tier and order total."""
    rate = DISCOUNT_RATES.get(customer_tier, 0)
    discount = round(order_total * rate, 2)
    return {
        "tier": customer_tier,
        "rate": f"{int(rate * 100)}%",
        "discount": discount,
        "final_total": round(order_total - discount, 2),
    }


@mcp.tool()
def create_order(customer_id: str, items: list[dict]) -> dict:
    """Place an order for a customer. Items need product_id and quantity."""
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


if __name__ == "__main__":
    mcp.run(transport="stdio")
