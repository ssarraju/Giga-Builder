"""
Stage 4: MCP at Scale — Feel the MCP Pain

3 MCP servers, 13 tools discovered dynamically.

Run it and notice:
  1. You're managing 3 server processes. Each needs to start, stay alive,
     and be monitored. That's infrastructure you didn't have in Stage 1.
  2. All 13 tool schemas get loaded into the context window at startup.
     Same context pressure as Stage 2, just sourced differently.
  3. When a tool call fails, you need to figure out which server it came
     from. The agent sees a flat list of tools. The routing is hidden.
  4. Server startup adds latency before the agent can do anything.

Run: python agent.py
"""

import asyncio
import json
import os
import time

from dotenv import load_dotenv
from openai import OpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()
client = OpenAI()
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

# Three separate servers to manage
SERVERS = {
    "inventory": StdioServerParameters(command="python", args=["inventory_server.py"]),
    "crm": StdioServerParameters(command="python", args=["crm_server.py"]),
    "notifications": StdioServerParameters(command="python", args=["notifications_server.py"]),
}


async def connect_server(name, params):
    """Connect to one MCP server and discover its tools."""
    read_stream, write_stream = None, None
    cm1 = stdio_client(params)
    transport = await cm1.__aenter__()
    read_stream, write_stream = transport

    session = ClientSession(read_stream, write_stream)
    await session.__aenter__()
    await session.initialize()

    tools_response = await session.list_tools()
    tools = []
    for t in tools_response.tools:
        tools.append({
            "definition": {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description or "",
                    "parameters": t.inputSchema,
                },
            },
            "server": name,
        })

    return session, tools, cm1


async def run():
    user_msg = (
        "Look up customer CUST-001, check inventory for LAPTOP-001, "
        "create an order for 2 laptops, send a confirmation email to the customer, "
        "and post an update to the #orders Slack channel."
    )

    print(f"User: {user_msg}\n")
    print(f"{'─' * 60}")
    print(f"Starting {len(SERVERS)} MCP servers...")

    sessions = {}
    all_tools = []
    tool_to_server = {}
    contexts = []

    start_time = time.time()

    for name, params in SERVERS.items():
        session, tools, ctx = await connect_server(name, params)
        sessions[name] = session
        contexts.append(ctx)
        for t in tools:
            all_tools.append(t["definition"])
            tool_to_server[t["definition"]["function"]["name"]] = {
                "server": name,
                "session": session,
            }
        print(f"  ✓ {name}: {len(tools)} tools")

    startup_time = time.time() - start_time
    schema_json = json.dumps(all_tools)

    print(f"\n{'─' * 60}")
    print(f"Servers running:    {len(SERVERS)}")
    print(f"Startup time:       {startup_time:.1f}s")
    print(f"Tools discovered:   {len(all_tools)} (across {len(SERVERS)} servers)")
    print(f"Tool schema size:   {len(schema_json):,} chars (~{len(schema_json) // 4:,} tokens)")
    print(f"{'─' * 60}")
    print()
    print("⚠  Notice: same context pressure as Stage 2 (all schemas loaded upfront),")
    print("   plus server infrastructure overhead and cross-process debugging.")
    print()

    messages = [
        {
            "role": "system",
            "content": (
                "You are an order processing agent with access to inventory, "
                "CRM, and notification tools. Be concise."
            ),
        },
        {"role": "user", "content": user_msg},
    ]

    step = 0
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
            step += 1
            name = call.function.name
            args = json.loads(call.function.arguments)
            route = tool_to_server.get(name)

            server_name = route["server"] if route else "???"
            print(f"  [{step}] [{server_name}] {name}({json.dumps(args)})")

            if route:
                result = await route["session"].call_tool(name, args)
                result_str = result.content[0].text if result.content else "{}"
            else:
                result_str = json.dumps({"error": f"No server for tool: {name}"})

            print(f"       → {result_str}")
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": result_str}
            )

    total_chars = sum(len(json.dumps(m, default=str)) for m in messages)
    print(f"\n{'─' * 60}")
    print(f"Total conversation size: {total_chars:,} chars (~{total_chars // 4:,} tokens)")
    print(f"Tool schemas alone:      {len(schema_json):,} chars (~{len(schema_json) // 4:,} tokens)")
    print(f"Schema overhead:         {len(schema_json) * 100 // max(total_chars, 1)}% of total context")

    # Cleanup
    for name, session in sessions.items():
        await session.__aexit__(None, None, None)
    for ctx in contexts:
        await ctx.__aexit__(None, None, None)


if __name__ == "__main__":
    asyncio.run(run())
