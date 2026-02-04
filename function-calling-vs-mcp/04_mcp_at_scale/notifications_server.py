"""MCP Server: Notifications Service (5 tools)"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Notifications Service")


@mcp.tool()
def send_email(to: str, subject: str, body: str) -> dict:
    """Send an email to a recipient."""
    return {"sent": True, "to": to, "subject": subject}


@mcp.tool()
def send_order_confirmation(order_id: str, customer_email: str) -> dict:
    """Send order confirmation email to customer."""
    return {"sent": True, "type": "order_confirmation", "order_id": order_id}


@mcp.tool()
def send_slack_message(channel: str, message: str) -> dict:
    """Send a message to a Slack channel."""
    return {"sent": True, "channel": channel}


@mcp.tool()
def send_slack_dm(user_id: str, message: str) -> dict:
    """Send a direct message to a Slack user."""
    return {"sent": True, "user_id": user_id}


@mcp.tool()
def send_sms(phone_number: str, message: str) -> dict:
    """Send an SMS notification."""
    return {"sent": True, "phone": phone_number}


if __name__ == "__main__":
    mcp.run(transport="stdio")
