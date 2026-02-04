"""
Stage 3: MCP Client — Dynamic Discovery

Same task as Stage 1, but the agent discovers tools from the MCP server
at runtime. No hardcoded tool definitions in the agent.

Compare with Stage 1:
  - Stage 1: 70 lines of tool definitions + 40 lines of implementations
  - Stage 3: 0 lines. The agent asks the server "what can you do?"

Run: python agent.py
"""

import asyncio
import json
import os

from dotenv import load_dotenv
from openai import OpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()
client = OpenAI()
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")


async def run():
    user_msg = (
        "Check if LAPTOP-001 is in stock, then create an order for customer "
        "CUST-001 for 2 laptops. Apply a gold tier discount."
    )

    print(f"User: {user_msg}\n")

    # Connect to MCP server
    server = StdioServerParameters(command="python", args=["server.py"])

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # Discover tools dynamically. No hardcoded schemas.
            tools_response = await session.list_tools()
            tools = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description or "",
                        "parameters": t.inputSchema,
                    },
                }
                for t in tools_response.tools
            ]
            tool_names = {t.name for t in tools_response.tools}

            schema_json = json.dumps(tools)
            print(f"Tools discovered:   {len(tools)} (from MCP server)")
            print(f"Tool schema size:   {len(schema_json):,} chars (~{len(schema_json) // 4:,} tokens)")
            print(f"Hardcoded schemas:  0 (all discovered at runtime)")
            print()

            messages = [
                {"role": "system", "content": "You are an order processing agent. Be concise."},
                {"role": "user", "content": user_msg},
            ]

            while True:
                response = client.chat.completions.create(
                    model=MODEL, messages=messages, tools=tools
                )
                msg = response.choices[0].message
                messages.append(msg)

                if not msg.tool_calls:
                    print(f"\nAgent: {msg.content}")
                    break

                for call in msg.tool_calls:
                    args = json.loads(call.function.arguments)
                    print(f"  [MCP] {call.function.name}({call.function.arguments})")

                    result = await session.call_tool(call.function.name, args)
                    result_str = result.content[0].text if result.content else "{}"
                    print(f"        → {result_str}")

                    messages.append(
                        {"role": "tool", "tool_call_id": call.id, "content": result_str}
                    )


if __name__ == "__main__":
    asyncio.run(run())
