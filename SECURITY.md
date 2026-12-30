# Security Policy

## Supported Versions

Only the latest commit on the `main` branch and the most recent tagged release are supported.

## Reporting a Vulnerability

Do not open a public issue for security vulnerabilities, exposed credentials, or personal data.
Report security concerns privately via email to `cs@nogear.kr` with:

- A concise summary of the issue and affected path
- Steps to reproduce or minimal proof of concept
- Suggested remediation if available

## Repository Guardrails

This public repository enforces automated checks via `scripts/safety_gate.py` and GitHub Actions CI:

- Zero personal data (emails outside official domains, phone numbers, national IDs)
- Zero credentials, tokens, private keys, or `.env` files
- Zero hardcoded local home or volume paths
- Deterministic asset generation (`brand_os.py`) and Anti-Slop linting (`brand_lint.py`)
