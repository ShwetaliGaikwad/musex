"""MCP integration point (Phase 3 scaffold).
Design: MUSEX connects to allow-listed MCP servers only; each discovered
tool is registered with a permission tier (read tools auto-run, write/
external tools go through the approval interrupt); tool descriptions are
hashed at registration and re-checked to detect silent redefinition;
every call is audit-logged. Live server connections are NOT yet wired —
register_mcp_tools() is the seam where the MCP client SDK plugs in."""
import hashlib
ALLOWLIST: list[str] = []  # server names Shwetali explicitly approves
def description_hash(desc: str) -> str:
    return hashlib.sha256(desc.encode()).hexdigest()[:16]
def register_mcp_tools(server: str, tools: list[dict]) -> list[str]:
    if server not in ALLOWLIST:
        raise PermissionError(f"MCP server '{server}' is not allow-listed")
    return [t["name"] for t in tools]
