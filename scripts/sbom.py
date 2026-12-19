"""SPDX bill of materials from requirements.lock. No extra package: the lock is the source."""

from __future__ import annotations

import json
from pathlib import Path


def locked(path: Path) -> list[tuple[str, str]]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "==" not in line:
            continue
        name, version = line.split("==", 1)
        out.append((name, version))
    return out


def document(packages: list[tuple[str, str]]) -> dict:
    return {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": "iot-data-hub",
        "documentNamespace": "https://titiswitch.local/sbom/iot-data-hub",
        "packages": [
            {"SPDXID": f"SPDXRef-Package-{i}", "name": name, "versionInfo": version,
             "downloadLocation": "NOASSERTION", "filesAnalyzed": False}
            for i, (name, version) in enumerate(packages)
        ],
    }


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    payload = document(locked(root / "requirements.lock"))
    dest = root / "build" / "sbom.spdx.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"{dest} ({len(payload['packages'])} packages)")


if __name__ == "__main__":
    main()
