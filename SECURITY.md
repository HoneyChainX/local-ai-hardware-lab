# Security policy

RunAtlas AI is a local-first experimental project. The initial beta supports single-user loopback operation only. No public server deployment, authentication, tenancy or benchmark uploads are supported.

## Reporting a vulnerability

If GitHub private vulnerability reporting is available for this repository, use the Security tab to submit a private report. If it is unavailable, contact the maintainer through an established private channel before sending details. Do not publish exploit details, credentials, raw data or identifying metadata in a public issue. If there is no private contact channel, do not include sensitive information in a request for one.

Include the affected commit or tag, a minimized synthetic reproduction, the impact and any proposed fix. No response-time guarantee or security certification is made.

## Operational boundary

Bind the application and its database to loopback only. Do not expose default development credentials, forward the local API to the Internet or treat origin checks as authentication. Review optional dependencies and only use trusted local model/runtime files. The benchmark agent's explicit consent and qualification gates remain separate.

The CI dependency audit is a point-in-time check for known advisories in the covered dependency sets, not a guarantee of security. Optional MCP preview dependencies, system packages, container images, model artifacts and runtime binaries require their own review.
