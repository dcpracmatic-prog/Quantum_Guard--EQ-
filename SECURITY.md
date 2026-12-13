# Security Policy

Autor: Arturo Salvador Balderas Hernández
ORCID: https://orcid.org/0009-0002-9090-8778

## Supported Versions

| Version | Supported |
| ------- | --------- |
| 0.2.x   | Yes       |
| < 0.2   | No        |

## Reporting a Vulnerability

Report vulnerabilities privately through GitHub Security Advisories
for this repository (Security tab, "Report a vulnerability"). Please
do not open a public issue for a security problem. You can expect an
acknowledgement within a few days and a fix or a clear explanation of
why a report is not accepted.

## Scope notes

- `eqg.security` is a fail-closed protocol monitor for run flows. It
  is not QPU attestation and does not prove hardware execution.
- `eqg.privacy` encrypts run artifacts at rest with AES-256-GCM.
  Both modules are optional and are not wired into the default
  `run` path; import them explicitly if you want them.
- IBM Quantum tokens are read from environment variables only and
  are never written to disk by this package.
