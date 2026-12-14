# MCP artifact admission and runtime boundaries — XBSTACK defensive lab

Recorded 2026-12-14 on Darwin ARM64 (macOS 27.0.1), Python 3.11.15, pip 26.1, OpenSSL 3.6.3. Protocol fixture: MCP 2025-11-25. All tests use self-authored inert fixtures, ephemeral keys, synthetic files and localhost only. No real malicious package, credentials, external services or production modification. This is a research reproduction, not an official MCP standard or production security certification.

## Reproduce
Copy this directory to an independent temporary working directory; retain original JSON receipts before rerunning. Use the validated interpreter and already-installed dependencies. Scripts write result JSON beside themselves.

- python3 admission-fixture.py
- python3 crypto-artifact-control.py
- python3 stdio-admission-lab.py
- python3 sandbox-system-control.py
- python3 sandbox-system-boundary-lab.py
- python3 host-tool-gate-lab.py
- python3 integrated-mcp-boundary-lab.py

The crypto test uses an existing Homebrew OpenSSL absolute path and offline pip dry-run; verify environment before running. No third-party MCP SDK is required. The legacy macOS sandbox profiles are deliberately narrow controls for the selected lab resources only, not a deployable sandbox. The historical sandbox-boundary-lab.py and sandbox-preflight-control.py diagnostic scripts retain unexpected outcomes; a nonzero exit is possible. Never replace results to force a pass.

## Original bounded observations
| Test group | Expected outcome matched |
| --- | ---: |
| Admission and environment inheritance | 10/10 |
| Ed25519 manifest, independently pinned digest and pip offline dry-run | 11/11 |
| Actual stdio startup and revocation | 16/16 |
| Selected system-path resource comparisons | 6/6 |
| Host dispatch, pagination and tool-list change | 20/20 |
| Integrated MCP runtime boundary | 13/13 |
| Primary bounded checks | 76/76 |
| Historical PATH resource diagnostics | 3/6 |
| Historical PATH preflight diagnostics | 1/2 |
| System-path preflight | 2/2 |
| Diagnostic controls | 6/10 |
| All recorded observations | 82/86 |

A valid signature is over a JSON manifest containing the replacement artifact digest, not the wheel itself; it does not carry forward independently approved old digests. The real stdio fixture tests initialize, notifications/initialized and full discovery. Host dispatch uses two pages, a list_changed notification, a separate server receive log: seven denied decisions sent zero tools/call frames, two allowed decisions reached the fixture. In the integrated comparison each of two sessions calls fixture_probe once; the same artifact and tool manifest have different selected read/write/loopback access. Four unexpected diagnostic outcomes are retained. No general race-free authorization, SDK interoperability, registry attestation, malicious-code detection, full sandbox or production security claim is established.

The original scripts and recorded JSON are byte-identical to the reviewed local evidence. SHA256SUMS covers the released files. This public subset excludes the private author-review archive and editorial records. Repository MIT license applies to this self-authored lab. References: https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle and https://github.com/advisories/GHSA-997x-r2vh-w8r5. No website article link until its actual public URL has been verified.
