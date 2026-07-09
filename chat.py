import asyncio
import json
import sys

import ollama

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


MODEL = "gemma4:e4b"
client = ollama.Client(host="http://localhost:11434")

# ---------- ANSI COLORS ----------
RESET = "\033[0m"
GREY = "\033[90m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
# ---------------------------------


async def main():
    server = StdioServerParameters(
        command=sys.executable,
        args=["mcp_server.py"],
    )

    history = [
        {
            "role": "system",
            "content": (
                "You are an AI coding assistant.\n"
                "You have access to filesystem tools through MCP.\n"
                "Never invent file contents.\n"
                "Whenever the user asks about files, directories, code, searching, "
                "editing, reading, writing, or deleting, ALWAYS use the appropriate tool."
            ),
        }
    ]

    async with stdio_client(server) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            tool_result = await session.list_tools()

            ollama_tools = []

            for tool in tool_result.tools:
                ollama_tools.append(
                    {
                        "type": "function",
                        "function": {
                            "name": tool.name,
                            "description": tool.description or "",
                            "parameters": tool.inputSchema,
                        },
                    }
                )

            print("=" * 70)
            print(f"{GREEN}Connected to MCP Server{RESET}")
            print("=" * 70)

            print("\nAvailable tools:\n")

            for tool in tool_result.tools:
                print(f"  • {tool.name}")

            print("\nType 'exit' to quit.")
            print("=" * 70)

            while True:
                print()
                user = input(f"{CYAN}You:{RESET} ")

                if user.lower() in {"exit", "quit"}:
                    break

                history.append(
                    {
                        "role": "user",
                        "content": user,
                    }
                )

                while True:
                    stream = client.chat(
                        model=MODEL,
                        messages=history,
                        tools=ollama_tools,
                        think=True,
                        stream=True,
                    )

                    msg = {
                        "role": "assistant",
                        "content": "",
                        "thinking": "",
                        "tool_calls": None,
                    }

                    printed_thinking = False
                    printed_response = False

                    for chunk in stream:
                        part = chunk["message"]

                        if part.get("thinking"):
                            if not printed_thinking:
                                print(f"\n{GREY}Thinking:{RESET}")
                                printed_thinking = True

                            print(
                                f"{GREY}{part['thinking']}{RESET}",
                                end="",
                                flush=True,
                            )

                            msg["thinking"] += part["thinking"]

                        if part.get("content"):
                            if printed_thinking and not printed_response:
                                print()

                            if not printed_response:
                                print(f"\n{GREEN}Assistant:{RESET} ", end="", flush=True)
                                printed_response = True

                            print(part["content"], end="", flush=True)

                            msg["content"] += part["content"]

                        if part.get("tool_calls"):
                            msg["tool_calls"] = part["tool_calls"]

                    print()

                    history.append(msg)

                    tool_calls = msg.get("tool_calls")

                    if not tool_calls:
                        break

                    for call in tool_calls:
                        fn = call["function"]["name"]
                        args = call["function"].get("arguments", {})

                        print()
                        print(f"{YELLOW}Running Tool:{RESET} {fn}")

                        if args:
                            print(json.dumps(args, indent=2))

                        try:
                            result = await session.call_tool(fn, args)

                            if hasattr(result, "content"):
                                output = "\n".join(
                                    getattr(part, "text", str(part))
                                    for part in result.content
                                )
                            else:
                                output = str(result)

                        except Exception as e:
                            output = f"Tool Error: {e}"

                        print(f"{GREY}{output}{RESET}")

                        history.append(
                            {
                                "role": "tool",
                                "name": fn,
                                "content": output,
                            }
                        )


if __name__ == "__main__":
    asyncio.run(main())
