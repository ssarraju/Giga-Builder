"""MCP Server: Inventory Service (3 tools)"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Inventory Service")

PRODUCTS = {
    "LAPTOP-001": {"name": "ThinkPad X1", "price": 1299.99, "stock": 45},
    "MOUSE-001": {"name": "MX Master 3S", "price": 99.99, "stock": 200},
    "KEYBOARD-001": {"name": "HHKB Professional", "price": 249.99, "stock": 75},
    "MONITOR-001": {"name": "Dell U2723QE", "price": 619.99, "stock": 30},
    "HEADSET-001": {"name": "Sony WH-1000XM5", "price": 349.99, "stock": 60},
}


@mcp.tool()
def check_inventory(product_id: str) -> dict:
    """Check stock level for a product."""
    product = PRODUCTS.get(product_id)
    if not product:
        return {"error": f"Product {product_id} not found"}
    return {"product_id": product_id, **product}


@mcp.tool()
def list_products() -> list[dict]:
    """List all available products with current stock levels."""
    return [{"product_id": k, **v} for k, v in PRODUCTS.items()]


@mcp.tool()
def update_stock(product_id: str, quantity_change: int) -> dict:
    """Update stock. Positive to add, negative to remove."""
    product = PRODUCTS.get(product_id)
    if not product:
        return {"error": f"Product {product_id} not found"}
    product["stock"] += quantity_change
    return {"product_id": product_id, "new_stock": product["stock"]}


if __name__ == "__main__":
    mcp.run(transport="stdio")
