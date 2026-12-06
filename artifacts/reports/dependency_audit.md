# Dependency audit (requirements.txt)

Checked 2026-12-06 against OSV.dev (`api.osv.dev/v1/querybatch`, the database pip-audit reads), 142 packages as pinned in
`requirements.txt` (unpinned lines: the version installed in `.venv`), then with `uvx pip-audit -r requirements.txt`:
191 known vulnerabilities in 18 packages.

Upgraded the same day (outgoing-fetch set): anyio 4.16.0, certifi 2026.11.20, cryptography 51.0.1, requests 2.34.2,
urllib3 2.8.0, plus typing_extensions 4.16.0 (anyio 4.16 needs it). `pip check` clean, 746 backend tests pass, pip-audit
after: 175 in 13 packages, none of the upgraded ones. The rows below marked *upgraded* are cleared.

The 18 packages before the upgrade: "Live path" says whether the API on Fly reaches the vulnerable code.

| package | pinned | fixed in | advisories | worst | live path |
|---|---|---|---|---|---|
| starlette | 0.52.1 | 1.3.1 | 10 | HIGH | yes: every request (Host header, form limits). Needs FastAPI >= 0.16x (latest 0.165.2 needs starlette >= 1.6) |
| certifi (*upgraded* 2026.11.20) | 2026.4.22 | 2026.10.18 | 2 | CRITICAL | yes: CA bundle for every outgoing HTTPS fetch (DSDA, BMKG, OpenWeather, GES DISC, Supabase) |
| urllib3 (*upgraded* 2.8.0) | 2.7.0 | 2.8.0 | 6 | HIGH | yes: outgoing fetches through requests |
| requests (*upgraded* 2.34.2) | 2.32.5 | 2.33.0 | 2 | MODERATE | yes, but the advisory is in `extract_zipped_paths` (not used) |
| anyio (*upgraded* 4.16.0) | 4.13.0 | 4.14.2 | 4 | CRITICAL | partly: async runtime; the critical one is TLSStream host-name encoding |
| cryptography (*upgraded* 51.0.1) | 48.0.0 | 50.0.0 | 7 | HIGH | indirect (TLS via bundled OpenSSL) |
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

Still open: starlette 1.x needs a FastAPI jump (0.136 -> 0.165), then python-multipart; the rest are not on the live path. Re-run: `uvx pip-audit -r requirements.txt`.
