#!/usr/bin/env python3
"""Test FastMCP server functionality."""

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    print("ERROR: FastMCP not installed. Run: pip install mcp")
    exit(1)

# Create MCP server
mcp = FastMCP("Test Server")

@mcp.tool()
def hello_world(name: str = "World") -> dict:
    """
    A simple hello world tool.

    Args:
        name: Name to greet (default: "World")

    Returns:
        Dictionary with greeting message
    """
    return {
        "message": f"Hello, {name}!",
        "timestamp": "2024-01-01T00:00:00Z",
        "server": "Test Server"
    }

@mcp.tool()
def add_numbers(a: int, b: int) -> dict:
    """
    Add two numbers.

    Args:
        a: First number
        b: Second number

    Returns:
        Dictionary with sum
    """
    return {
        "a": a,
        "b": b,
        "sum": a + b
    }

if __name__ == "__main__":
    print("=" * 60)
    print("FastMCP Test Server")
    print("=" * 60)
    print("\nServer starting...")
    print("Tools available:")
    print("  1. hello_world(name: str) -> dict")
    print("  2. add_numbers(a: int, b: int) -> dict")
    print("\nPress Ctrl+C to stop")
    print("=" * 60)

    try:
        mcp.run()
    except KeyboardInterrupt:
        print("\n\n✓ Server stopped successfully")
