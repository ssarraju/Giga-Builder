# Function Calling vs MCP: A Progressive Example

Five stages that build on each other. Each one shows you where an approach works and where it breaks down. Run them in order.

## Setup

```bash
pip install -r requirements.txt
export OPENAI_API_KEY=your-key-here
```

## Stage 1: Function Calling (Simple)

```bash
cd 01_function_calling && python agent.py
```

3 tools. Everything is inline. Clean, simple, easy to debug. This is where function calling shines.

**What to notice:** The code is short. Tool definitions, implementations, and the agent loop all fit in one file. Easy to understand, easy to modify.

## Stage 2: Function Calling at Scale

```bash
cd 02_function_calling_at_scale && python agent.py
```

18 tools across 6 integrations (inventory, CRM, orders, email, Slack, analytics). Same approach as Stage 1, just more of it.

**What to notice:**
- Tool definitions alone are ~250 lines of hand-written JSON schemas
- The dispatcher is an 18-branch if/elif chain
- Every integration is hardcoded. Adding a 7th means editing this file.
- Check the "Tool schema size" output. That's context burned before the user says anything.

**The pain:** tight coupling, boilerplate, and a file that grows with every integration.

## Stage 3: MCP (Simple)

```bash
cd 03_mcp && python agent.py
```

Same 3 tools as Stage 1, but now the agent discovers them from an MCP server at runtime. Zero hardcoded schemas in the agent.

**What to notice:**
- The agent has no tool definitions. It asks the server "what can you do?"
- The server is a separate process. Tools and agent are decoupled.
- Compare the agent code to Stage 1. The agent is simpler. The complexity moved to the server.

## Stage 4: MCP at Scale

```bash
cd 04_mcp_at_scale && python agent.py
```

3 MCP servers (inventory, CRM, notifications), 13 tools discovered dynamically.

**What to notice:**
- You're now managing 3 server processes. That's infrastructure.
- Check the "Tool schema size" output. Same context pressure as Stage 2, just sourced differently.
- When a tool fails, which server is it from? The agent sees a flat list.
- Server startup adds latency before the agent can do anything.

**The pain:** infrastructure overhead, context pressure (same as function calling), cross-process debugging.

## Stage 5: Combined (The Right Architecture)

```bash
cd 05_combined && python agent.py
```

Custom business logic via function calling. Shared inventory service via MCP. Both in the same agent.

**What to notice:**
- `[Function]` calls execute locally. These are business rules only this agent needs.
- `[MCP]` calls go through the protocol to the inventory server. This is a shared service.
- The routing decision is explicit in the output.

**The point:** You don't choose between function calling and MCP. You use function calling for tools that are yours, and MCP for tools that are shared. The decision is about ownership, not technology.

## Summary

| Stage | Approach | Tools | Works Well | Breaks Down |
|-------|----------|-------|------------|-------------|
| 1 | Function calling | 3 | Simple, fast, full control | - |
| 2 | Function calling | 18 | - | Boilerplate, coupling, no reuse |
| 3 | MCP | 3 | Decoupled, discoverable | Extra infrastructure |
| 4 | MCP | 13 | - | Same context pressure, more infra |
| 5 | Both | 6 | Right tool for each job | - |
