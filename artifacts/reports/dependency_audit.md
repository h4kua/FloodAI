# Dependency audit

Checked 2026-12-06. First against OSV.dev (`api.osv.dev/v1/querybatch`, the database pip-audit reads), then with
`uvx pip-audit -r requirements.txt`.

## Result

| step | file audited | known vulnerabilities |
|---|---|---|
| start: one `requirements.txt` with everything (142 packages) | requirements.txt | 191 in 18 packages |
| certifi, urllib3, requests, anyio, cryptography upgraded | requirements.txt | 175 in 13 packages |
| runtime split, FastAPI/Starlette jump, the rest upgraded | requirements.txt (85 runtime packages) | **0** ("No known vulnerabilities found") |
| tornado, soupsieve, setuptools, dnspython upgraded | requirements-dev.txt (everything) | **0** ("No known vulnerabilities found") |

`requirements.txt` now holds only what the Dockerfile installs: the closure of the packages the API, the scheduler and
the snapshot subprocess import. Scripts, tests and notebooks install `requirements-dev.txt` (`-r requirements.txt` plus
62 packages). `pip check` is clean; 746 backend tests pass in the full venv, and 724 in a fresh venv built from
`requirements.txt` alone (the 5 script test files that need bs4 and other dev packages left out); `import api.main` works
there, and uvicorn answers `/healthz`, `/readyz`, `/predict/realtime-native` and `/reports` with 200.

CI (`.github/workflows/ci.yml`) installs `requirements-dev.txt`, then runs `pip-audit -r requirements.txt` and, for the
frontend, `npm audit --omit=dev` (0 vulnerabilities on 6 Dec 2026). A new advisory fails the build.

## The 18 packages

"Live path" says whether the API on Fly reaches the vulnerable code. The community report API (`/reports`, Laporan) is
on by default, so Pillow and python-multipart are on the live path; only SOS and family routes are off unless
`COMMUNITY_API_ENABLED=true`.

| package | was | now | worst | live path |
|---|---|---|---|---|
| starlette | 0.52.1 | 1.10.0 (with fastapi 0.136 -> 0.165.2, prometheus-fastapi-instrumentator 7.1.0 -> 8.1.0) | HIGH | yes: every request (Host header, form limits) |
| certifi | 2026.4.22 | 2026.11.20 | CRITICAL | yes: CA bundle for every outgoing HTTPS fetch |
| urllib3 | 2.7.0 | 2.8.0 | HIGH | yes: outgoing fetches through requests |
| requests | 2.32.5 | 2.34.2 | MODERATE | yes, but the advisory is in `extract_zipped_paths` (not used) |
| anyio | 4.13.0 | 4.16.0 (+ typing_extensions 4.16.0) | CRITICAL | partly: async runtime |
| cryptography | 48.0.0 | 51.0.1 | HIGH | indirect (TLS) |
| python-multipart | 0.0.29 | 0.0.34 | HIGH | yes: photo uploads to `/reports` |
| pillow | 12.2.0 | 13.0.0 | CRITICAL | yes: photo checks in `api/routes/community_reports.py` |
| PyJWT | 2.12.1 | 2.15.0 | CRITICAL | no: pulled in by supabase-auth; the API verifies no JWT |
| multidict | 6.7.1 | 6.9.1 | MODERATE | indirect (aiohttp) |
| dnspython | 2.8.0 | 2.9.2 (dev only) | HIGH | no |
| h2 / hpack | 4.3.0 / 4.1.0 | 4.4.1 / 4.2.0 | MODERATE | no: httpx runs without `http2=True` |
| filelock | 3.29.0 | 4.3.0 | HIGH | local only (`realtime_native/feature_builder.py`) |
| fsspec | 2026.4.0 | 2026.6.0 | HIGH | no |
| tornado | 6.5.5 | 6.6.1 (dev only) | HIGH | no: notebook tooling |
| soupsieve | 2.8.3 | 4.0.0 (dev only) | HIGH | no: bs4 in offline scripts |
| setuptools | 82.0.1 | 84.1.0 (dev only) | MODERATE | build time only |

FastAPI 0.16x keeps included routers as one route object each, so `tests/test_community_api_disabled.py` reads the
OpenAPI paths instead of `app.routes`.

Re-run: `uvx pip-audit -r requirements.txt` (runtime) and `uvx pip-audit -r requirements-dev.txt` (everything).
