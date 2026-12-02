# MCP Server (planned, Phase 8)

The blueprint schedules a Model Context Protocol server for a later phase. It is
**not** part of the running MVP.

## Design intent
- Use the official MCP SDK for Python.
- Expose a small subset of **safe, read-only** application tools.
- Reuse the same service + authorization layer as the REST API; never trust tool
  arguments for user identity — workspace identity is explicit per call.
- Document each tool's input schema, expected errors and permission requirements.
- Test unauthorized calls, invalid arguments, timeouts and duplicate requests.

## Safety boundaries
- No arbitrary SQL, shell, or unrestricted network access.
- Same tenant scoping and role checks as REST.
- Read-only in the first release; any write action requires the approval flow.