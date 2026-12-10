# Post-quantum TLS interoperability: X25519 vs X25519MLKEM768

XBSTACK independent engineering research. Published December 10, 2026.

## What the original experiments established

The bilingual report records 60 controlled loopback TLS attempts (30 per environment, each with 5 configurations × 6 repetitions). Each environment had 24 successful connections and 6 expected rejections. These are historical aggregate results already disclosed in the article, not new trials.

| Client/server configuration | macOS ARM64 OpenSSL 3.6.3 | Linux x86-64 OpenSSL 3.5.5 | Expected outcome |
|---|---:|---:|---|
| X25519 only | 1672 B | 1683 B | connected |
| X25519MLKEM768 only | 3938 B | 3947 B | connected |
| Dual-group server; classical client | 1682 B | 1693 B | connected |
| Dual-group server; hybrid client | 3938 B | 3947 B | connected |
| No common configured group | 240 B | 251 B | rejected |

OpenSSL handshake read + written counters are not throughput, latency, or total on-wire bytes. Fresh certificates and build differences affect byte counts. These tests verify selected TLS 1.3 negotiation and certificate/hostname checks, not cryptographic strength or browser trust. Hybrid key exchange does not by itself change certificate authentication, origin TLS, or application authorization.

## Reproduce a small subset locally

Use OpenSSL 3.5+ with the hybrid group enabled. On macOS, select the actual OpenSSL executable rather than assuming the system command is OpenSSL. Run exclusively on loopback using a fresh temporary directory and an unused port. No hosted API, service credentials, external scanning, or production configuration required.

First terminal:

```sh
O=/path/to/openssl
"$O" version
"$O" list -tls1_3 -tls-groups
D=$(mktemp -d)
cd "$D"
"$O" req -x509 -newkey rsa:2048 -nodes -keyout key.pem -out cert.pem -days 1 -subj /CN=localhost -addext subjectAltName=DNS:localhost
# Keep this terminal running; pick an unused loopback port.
"$O" s_server -accept 127.0.0.1:9443 -cert cert.pem -key key.pem -tls1_3 -groups X25519MLKEM768 -www -quiet
```

Second terminal, using the same directory for the disposable public certificate:

```sh
O=/path/to/openssl
cd /path/to/the/temporary-directory
"$O" s_client -connect 127.0.0.1:9443 -servername localhost -verify_hostname localhost -CAfile cert.pem -verify_return_error -tls1_3 -groups X25519MLKEM768 </dev/null
```

Check the exit code, TLS version, verification status, negotiated group and handshake counters. Stop the server and repeat with both groups changed to X25519. Then leave the server classical-only and request the hybrid-only group; the handshake should fail. Remove the disposable directory once both terminals are done; never use this self-signed test certificate in production.

## Fresh smoke-test receipt (December 10)

Executed separately from the historical 60 attempts: OpenSSL 3.6.3 9 Jun 2026 (Library: OpenSSL 3.6.3 9 Jun 2026), local macOS arm64, three disposable loopback connections.

| Server | Client | Exit | Expected outcome observed | Read/write bytes |
|---|---|---:|---|---|
| X25519 | X25519 | 0 | connected | 1359 / 313 |
| X25519MLKEM768 | X25519MLKEM768 | 0 | connected | 2447 / 1491 |
| X25519 | X25519MLKEM768 | 1 | expected rejection | 7 / 1411 |

All three expected outcomes passed. This small test does not reproduce the full experiment matrix, certificate chain, algorithm-size observations, or published adoption study. No latency, security-equivalence, or production claim.

## Sources and analysis

- [English full research](https://www.xbstack.com/en/ai/post-quantum-cryptography/?utm_source=github&utm_medium=referral&utm_campaign=post_quantum_cryptography&utm_content=pqc_research_note)
- [中文完整研究](https://www.xbstack.com/ai/post-quantum-cryptography/?utm_source=github&utm_medium=referral&utm_campaign=post_quantum_cryptography&utm_content=pqc_research_note)
- [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final), [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final), [FIPS 205](https://csrc.nist.gov/pubs/fips/205/final)
- [OpenSSL s_client documentation](https://docs.openssl.org/3.5/man1/openssl-s_client/)
- [Hugging Face post-quantum SSH deployment notes](https://huggingface.co/blog/ssh-post-quantum): separate key exchange from host authentication; retain strict host verification.

Public research note and reproducible command example only. The original private lab source, raw logs, and internal repository materials are not part of this publication. Existing repository terms apply to this note; no license is asserted for any unpublished materials.
