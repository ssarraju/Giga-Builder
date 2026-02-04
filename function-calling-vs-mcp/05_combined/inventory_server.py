"""
MCP Server: Shared inventory service.
Multiple agents (sales, support, fulfillment) can connect to this.
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Inventory Service")

PRODUCTS = {
    "LAPTOP-001": {"name": "ThinkPad X1", "price": 1299.99, "stock": 45},
    "MOUSE-001": {"name": "MX Master 3S", "price": 99.99, "stock": 200},
    "KEYBOARD-001": {"name": "HHKB Professional", "price": 249.99, "stock": 75},
}

CUSTOMERS = {
    "CUST-001": {"name": "Acme Corp", "tier": "gold", "credit_limit": 50000},
    "CUST-002": {"name": "Globex Inc", "tier": "silver", "credit_limit": 25000},
}

ORDERS = []


@mcp.tool()
def check_inventory(product_id: str) -> dict:
    """Check stock level for a product."""
    product = PRODUCTS.get(product_id)
    if not product:
        return {"error": f"Product {product_id} not found"}
    return {"product_id": product_id, **product}


@mcp.tool()
def list_products() -> list[dict]:
    """List all available products."""
    return [{"product_id": k, **v} for k, v in PRODUCTS.items()]


@mcp.tool()
def get_customer(customer_id: str) -> dict:
    """Look up customer details."""
    customer = CUSTOMERS.get(customer_id)
    if not customer:
        return {"error": f"Customer {customer_id} not found"}
    return {"customer_id": customer_id, **customer}


@mcp.tool()
def create_order(customer_id: str, items: list[dict]) -> dict:
    """Place an order. Items need product_id and quantity."""
    customer = CUSTOMERS.get(customer_id)
    if not customer:
        return {"error": f"Customer {customer_id} not found"}
    total = 0
    for item in items:
        product = PRODUCTS.get(item["product_id"])
        if not product:
            return {"error": f"Product {item['product_id']} not found"}
        if product["stock"] < item["quantity"]:
            return {"error": f"Insufficient stock for {product['name']}"}
        total += product["price"] * item["quantity"]
    for item in items:
        PRODUCTS[item["product_id"]]["stock"] -= item["quantity"]
    order_id = f"ORD-{len(ORDERS) + 1:04d}"
    order = {"order_id": order_id, "customer_id": customer_id, "total": round(total, 2), "status": "confirmed"}
    ORDERS.append(order)
    return order


if __name__ == "__main__":
    mcp.run(transport="stdio")
