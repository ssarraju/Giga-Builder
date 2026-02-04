"""MCP Server: CRM Service (5 tools)"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("CRM Service")

CUSTOMERS = {
    "CUST-001": {"name": "Acme Corp", "email": "orders@acme.com", "tier": "gold", "credit_limit": 50000},
    "CUST-002": {"name": "Globex Inc", "email": "info@globex.com", "tier": "silver", "credit_limit": 25000},
    "CUST-003": {"name": "Initech", "email": "purchasing@initech.com", "tier": "platinum", "credit_limit": 100000},
}

ORDERS = []


@mcp.tool()
def get_customer(customer_id: str) -> dict:
    """Look up customer details by ID."""
    customer = CUSTOMERS.get(customer_id)
    if not customer:
        return {"error": f"Customer {customer_id} not found"}
    return {"customer_id": customer_id, **customer}


@mcp.tool()
def search_customers(query: str, field: str = "name") -> list[dict]:
    """Search customers by name or email."""
    return [
        {"customer_id": k, **v}
        for k, v in CUSTOMERS.items()
        if query.lower() in v.get(field, "").lower()
    ]


@mcp.tool()
def create_customer(name: str, email: str, tier: str = "bronze") -> dict:
    """Create a new customer record."""
    cid = f"CUST-{len(CUSTOMERS) + 1:03d}"
    CUSTOMERS[cid] = {"name": name, "email": email, "tier": tier, "credit_limit": 10000}
    return {"customer_id": cid, **CUSTOMERS[cid]}


@mcp.tool()
def create_order(customer_id: str, items: list[dict]) -> dict:
    """Place an order. Items need product_id and quantity."""
    customer = CUSTOMERS.get(customer_id)
    if not customer:
        return {"error": f"Customer {customer_id} not found"}
    order_id = f"ORD-{len(ORDERS) + 1:04d}"
    order = {"order_id": order_id, "customer_id": customer_id, "items": items, "status": "confirmed"}
    ORDERS.append(order)
    return order


@mcp.tool()
def get_order(order_id: str) -> dict:
    """Get order details by ID."""
    for order in ORDERS:
        if order["order_id"] == order_id:
            return order
    return {"error": f"Order {order_id} not found"}


if __name__ == "__main__":
    mcp.run(transport="stdio")
