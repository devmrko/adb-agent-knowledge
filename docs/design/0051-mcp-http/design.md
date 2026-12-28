# Portable MCP HTTP launcher

Use one entry point for stdio and explicitly selected Streamable HTTP.
Both resolve a single startup profile from CLI, process environment, checkout
.env, then core. HTTP requires a port and binds only IPv4 loopback /mcp.
Require the exact upstream Host and reject browser origins. Only use on
trusted hosts. TLS and user/device authentication belong at the reverse proxy.
One process per trusted client because credentials, origin and tool selection
are process-wide. No tenant isolation by port or profile. No DB changes.
Verify precedence, invalid ports, startup, tool discovery and host/origin rejection.
