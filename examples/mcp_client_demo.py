"""Start the MCP server and call its tools, the way an AI assistant would.

Run from the repo root:  python examples/mcp_client_demo.py
"""

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent


async def main():
    params = StdioServerParameters(command=sys.executable, args=["-m", "scheme_finder.mcp_server"], cwd=str(ROOT))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("Tools:", [t.name for t in tools.tools])

            res = await session.call_tool("find_schemes", {"query": "pension for street vendor", "top_k": 2})
            print("\nfind_schemes:\n", res.content[0].text)

            res = await session.call_tool("check_eligibility", {"profile": {"age": 72, "gender": "female"}})
            print("\ncheck_eligibility (first 600 chars):\n", res.content[0].text[:600])


if __name__ == "__main__":
    asyncio.run(main())
