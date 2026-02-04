"""
Stage 5: Combined — The Right Architecture

Custom business logic via function calling.
Shared inventory service via MCP.
Both in the same agent, same conversation.

This is the pattern most production agents end up with.

Run: python agent.py
"""

import asyncio
import json
import os

from dotenv import load_dotenv
from openai import OpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

import custom_tools

load_dotenv()
client = OpenAI()
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

SYSTEM_PROMPT = """You are an order processing agent.

You have two types of tools:
- Business logic (calculate_discount, validate_order): internal rules
- Inventory service (check_inventory, list_products, get_customer, create_order): shared warehouse system

When processing an order:
1. Look up the customer
2. Check inventory
3. Validate the order
4. Calculate the discount
5. Create the order

Be concise."""


async def run():
    user_msg = (
        "Process an order for customer CUST-001. "
        "They want 2 laptops (LAPTOP-001) and 3 keyboards (KEYBOARD-001)."
    )

    print(f"User: {user_msg}\n")

    server = StdioServerParameters(command="python", args=["inventory_server.py"])

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # Discover MCP tools
            mcp_response = await session.list_tools()
            mcp_tools = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description or "",
                        "parameters": t.inputSchema,
                    },
                }
                for t in mcp_response.tools
            ]
            mcp_tool_names = {t.name for t in mcp_response.tools}

            # Combine both
            all_tools = custom_tools.TOOL_DEFINITIONS + mcp_tools

            fc_names = [t["function"]["name"] for t in custom_tools.TOOL_DEFINITIONS]
            mcp_names = sorted(mcp_tool_names)

            print(f"{'─' * 60}")
            print(f"Function calling tools: {fc_names}")
            print(f"MCP tools (discovered): {mcp_names}")
            print(f"Total tools:            {len(all_tools)}")
            print(f"{'─' * 60}\n")

            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
            ]

            while True:
                response = client.chat.completions.create(
                    model=MODEL, messages=messages, tools=all_tools
                )
                msg = response.choices[0].message
                messages.append(msg)

                if not msg.tool_calls:
                    print(f"\nAgent: {msg.content}")
                    break

                for call in msg.tool_calls:
                    name = call.function.name
                    args = call.function.arguments

                    if name in mcp_tool_names:
                        # Shared service: route through MCP
                        print(f"  [MCP]      {name}({args})")
                        result = await session.call_tool(name, json.loads(args))
                        result_str = result.content[0].text if result.content else "{}"
                    else:
                        # Business logic: execute locally
                        print(f"  [Function] {name}({args})")
                        result_str = custom_tools.execute(name, args)

                    print(f"             → {result_str}")
                    messages.append(
                        {"role": "tool", "tool_call_id": call.id, "content": result_str}
                    )


if __name__ == "__main__":
    asyncio.run(run())
