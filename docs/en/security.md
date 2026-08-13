# Security & Privacy

## Local-first promise

Codex Task Board is designed to run entirely on your machine.

It:

- reads local git metadata
- optionally reads local Codex sqlite metadata
- writes only a local JSON registry and config files

It does **not**:

- require an account
- phone home
- upload source code
- open outbound network connections for core scanning

The web dashboard is local HTTP only.

## Trust boundaries

### Trusted inputs

- your filesystem paths in `scan_roots`
- git repositories you already have locally
- optional Codex local state database

### Sensitive data that may appear in output

- absolute local paths
- branch names
- commit subjects
- Codex thread titles / previews (if enabled)

Treat CLI output and screenshots as potentially internal.

## Web server exposure

Default bind: `127.0.0.1:8765`

Recommendations:

- keep localhost binding for personal machines
- do not expose to `0.0.0.0` on untrusted networks
- if you must share on LAN, put it behind your own access control

There is currently **no authentication layer**.

## Destructive actions

v0.1 does **not** auto-delete:

- branches
- worktrees
- files

Registry edits only change local JSON metadata.

## Codex metadata access

When `enable_codex = true`, the tool opens the local sqlite DB read-only.

It may surface thread titles and ids. If you share board output publicly, redact those fields.

To disable completely:

```toml
enable_codex = false
```

## Reporting security issues

If you find a vulnerability:

1. Open a GitHub issue with a non-exploitative description, or
2. Contact the maintainer privately if the issue is sensitive

Please avoid including secrets in public issue text.
