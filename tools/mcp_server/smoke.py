"""Synthetic local stdio protocol smoke; no models, remote tools or real benchmarks."""

import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "tools.mcp_server.server"]
    )
    async with asyncio.timeout(30):
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                assert {item.name for item in tools.tools} == {
                    "memory_estimate",
                    "compare_hardware",
                    "compatibility",
                    "model_candidates",
                    "configuration_candidates",
                    "cost_scenario",
                }
                request = {
                    "purchase_price": "1000",
                    "price_date": "2026-12-12",
                    "currency": "ILS",
                    "average_watts": "250",
                    "hours": "100",
                    "tariff_per_kwh": "0.6",
                }
                result = await session.call_tool("cost_scenario", {"request": request})
                assert not result.isError
                data = result.structuredContent
                if data is None:
                    data = json.loads(result.content[0].text)
                assert float(data["total_cost"]) == 1015
                assert data["throughput_per_currency"] is None
                rejected = await session.call_tool(
                    "cost_scenario", {"request": dict(request, average_watts="-1")}
                )
                assert rejected.isError
    print("Synthetic local MCP protocol smoke passed.")


if __name__ == "__main__":
    asyncio.run(main())
