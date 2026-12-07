# MCP principle management

Expose knowledge_principles (read complete owner bundle) and knowledge_principle_save
(add/update one complete rule) in core and inherited profiles. Reuse authenticated
GET/PUT /api/v1/principles; no new schema, credentials, or approval authority.

Save requires action, expected_version, approved=true and change_note. Fetch current
bundle, reject stale version, duplicate add or missing update, preserve all other rules,
validate PrincipleWrite, then PUT with the same expected_version. Concurrent changes
are rejected by the existing atomic DB version check. Never auto-retry conflicts.
A lost response requires rereading current state; no blind retries. Only explicit user
principle edits authorize writes; ordinary automatic memory capture does not.

Validate MCP schema, catalog, preservation, stale versions, approval, API authentication,
and existing API history/isolation. No real user principles should change in tests.
