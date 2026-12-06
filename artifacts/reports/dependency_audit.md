# Dependency audit (requirements.txt)

Checked 2026-12-06 against OSV.dev (`api.osv.dev/v1/querybatch`, the database pip-audit reads), 142 packages as pinned in
`requirements.txt` (unpinned lines: the version installed in `.venv`). pip-audit itself was not available here.

18 packages have known advisories. "Live path" says whether the API on Fly reaches the vulnerable code.

| package | pinned | fixed in | advisories | worst | live path |
|---|---|---|---|---|---|
| starlette | 0.52.1 | 1.3.1 | 10 | HIGH | yes: every request (Host header, form limits). Needs FastAPI >= 0.16x (latest 0.165.2 needs starlette >= 1.6) |
| certifi | 2026.4.22 | 2026.10.18 | 2 | CRITICAL | yes: CA bundle for every outgoing HTTPS fetch (DSDA, BMKG, OpenWeather, GES DISC, Supabase) |
| urllib3 | 2.7.0 | 2.8.0 | 6 | HIGH | yes: outgoing fetches through requests |
| requests | 2.32.5 | 2.33.0 | 2 | MODERATE | yes, but the advisory is in `extract_zipped_paths` (not used) |
| anyio | 4.13.0 | 4.14.2 | 4 | CRITICAL | partly: async runtime; the critical one is TLSStream host-name encoding |
| cryptography | 48.0.0 | 50.0.0 | 7 | HIGH | indirect (TLS via bundled OpenSSL) |
| PyJWT | 2.12.1 | 2.15.0 | 30 | CRITICAL | no: pulled in by supabase-auth; the API verifies no JWT |
| python-multipart | 0.0.29 | 0.0.31 | 8 | HIGH | no on Fly: form/upload routes are the community API, off unless `COMMUNITY_API_ENABLED=true` |
| pillow | 12.2.0 | 13.0.0 | 88 | CRITICAL | no on Fly: only `api/routes/community_reports.py` (off) |
| multidict | 6.7.1 | 6.9.1 | 2 | MODERATE | indirect (aiohttp) |
| dnspython | 2.8.0 | 2.9.2 | 2 | HIGH | indirect |
| h2 / hpack | 4.3.0 / 4.1.0 | 4.4.1 / 4.2.0 | 2 / 2 | MODERATE | no: httpx runs without `http2=True` |
| tornado | 6.5.5 | 6.6.1 | 18 | HIGH | no: notebook tooling, not imported by the app |
| soupsieve | 2.8.3 | 4.0.0 | 12 | HIGH | no: bs4 only in offline scripts |
| filelock | 3.29.0 | 4.3.0 | 36 | HIGH | local only (`realtime_native/feature_builder.py`, one process) |
| fsspec | 2026.4.0 | 2026.6.0 | 2 | HIGH | no |
| setuptools | 82.0.1 | 84.1.0 | 3 | MODERATE | build time only |

Not upgraded: v1.0 is frozen to bug fixes, and starlette 1.x needs a FastAPI major jump (0.136 -> 0.165). The smallest safe
step is the outgoing-fetch set (certifi, urllib3, requests, anyio, cryptography), which needs no API change; then FastAPI +
starlette + python-multipart with the full test suite. Re-run: `uvx pip-audit -r requirements.txt`.
