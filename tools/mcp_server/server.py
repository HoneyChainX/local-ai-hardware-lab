"""Optional local stdio MCP entry point. No network clients or execution tools."""

from lahl_simulation.agent_tools import (
    compare_hardware,
    compatibility,
    configuration_candidates,
    cost_scenario,
    memory_estimate,
    model_candidates,
)
from mcp.server.fastmcp import FastMCP


def create_server() -> FastMCP:
    server = FastMCP("Local AI Hardware Lab")
    for tool in (
        memory_estimate,
        compare_hardware,
        compatibility,
        model_candidates,
        configuration_candidates,
        cost_scenario,
    ):
        server.tool()(tool)
    return server


if __name__ == "__main__":
    create_server().run(transport="stdio")
