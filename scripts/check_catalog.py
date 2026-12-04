#!/usr/bin/env python3
"""OSS release gate (2026-12-03 discovery batch): the packaged catalog and the README
face counts must match the live reflection of the very tree being shipped.

Pure stdlib, no node, no service tree — runs from the repository root of the OSS
mirror (where sdk/python has been re-rooted to /, so agentdata/ sits next to scripts/;
the README is README.md there — the export materializes README.en.md under that name).
Monorepo-side, the equivalent machine gate is the pytest
tests/test_meta_faces_freshness.py plus `node service/shared/gateway/gen-meta-faces.mjs
--check` (field-level, registry-joined); this script is the mirror's own tripwire.
"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import agentdata  # noqa: E402
from agentdata import capabilities  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]


def fail(msg: str) -> None:
    print(f"FAIL {msg}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    caps, errors = capabilities.collect_lazy()
    if errors:
        fail(f"live reflection degraded — fix the import failures first: {errors}")
    live = {f["face"]: d["domain"] for d in caps["realtime"] for f in d["faces"]}
    if not live:
        fail("live reflection returned zero faces")

    slim_path = pathlib.Path(agentdata.__file__).parent / "faces.json"
    if not slim_path.exists():
        fail("agentdata/faces.json (the in-package catalog) is missing — the wheel would ship "
             "without a versioned catalog; regenerate via the SDK release pipeline")
    slim = json.loads(slim_path.read_text(encoding="utf-8"))
    if slim.get("sdk_version") != agentdata.__version__:
        fail(f"in-package catalog stamps {slim.get('sdk_version')}, tree is {agentdata.__version__} — "
             f"regenerate AFTER the version bump, same release")
    committed = {f["face"] for f in slim.get("faces", [])}
    if committed != set(live):
        missing = sorted(set(live) - committed)[:5]
        extra = sorted(committed - set(live))[:5]
        fail(f"in-package catalog face set drifted (missing {missing} / extra {extra})")

    # curated discovery aliases (0.3.84): a stale face name in _aliases.json fails SILENTLY on
    # the query path (the alias just stops matching) — the same drift class the checks above
    # guard, so it gets its own tripwire here and in tests/test_discovery_query.py.
    alias_path = pathlib.Path(agentdata.__file__).parent / "_aliases.json"
    if alias_path.exists():
        raw = json.loads(alias_path.read_text(encoding="utf-8"))
        stale = sorted({f for faces in raw.get("aliases", {}).values() for f in faces
                        if f not in live})
        if stale:
            fail(f"_aliases.json points at faces absent from the live catalog (renamed faces?): {stale}")

    # README resolves per layout: the monorepo keeps README.en.md beside the package;
    # the OSS export re-roots it to the repo root as README.md (the zh README never
    # exports). Both carry the same commands badge (export ALIGN keeps them equal).
    # 0.3.87: the export-layout miss fired red on the v0.3.86 tag CI — this gate must
    # run green in BOTH layouts before any tag is pushed.
    readme_path = ROOT / "README.en.md"
    if not readme_path.exists():
        readme_path = ROOT / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    badge = re.search(r"badge/(\d+)_commands-(\d+)_domains", readme)
    if not badge:
        fail("README.en.md commands badge anchor not found — the count-check pattern drifted, "
             "re-anchor it (never delete the check)")
    faces_n, domains_n = int(badge.group(1)), int(badge.group(2))
    live_domains = {d for d in live.values()}
    if faces_n != len(live):
        fail(f"README badge says {faces_n} commands, catalog has {len(live)}")
    if domains_n != len(live_domains):
        fail(f"README badge says {domains_n} domains, catalog has {len(live_domains)}")

    print(f"OK catalog faces={len(live)} domains={len(live_domains)} sdk={agentdata.__version__} "
          f"(in-package catalog + README badge agree with the live reflection)")


if __name__ == "__main__":
    main()
