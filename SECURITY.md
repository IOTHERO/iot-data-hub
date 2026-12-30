# Security

## Reporting a vulnerability

Write to the maintainer of this repository. Include the version, the route or device, and what
you observed. Do not include passwords, device secrets, or a live plant address.

Give the project 90 days to ship a fix before publishing details. A report that describes
impact without a step-by-step attack is enough.

## What ships

`python scripts/sbom.py` writes `build/sbom.spdx.json` from `requirements.lock` (SPDX 2.3).
CI already runs `pip-audit` on that lock and `bandit` on the Python tree
(`docs/security-assessment.md`).

Firmware images are SHA-256 checked. When `HUB_FIRMWARE_SIGNING_KEY` holds an Ed25519 private
key, each release is also signed. A device that has `HUB_FIRMWARE_PUBLIC_KEY` refuses an image
whose signature does not match.

## Zones

Plaintext field buses stay in the `field` zone. The path off the site is the hub uplink, which
is TLS. See `hub/zones.py`.
