"""Shared phases callable from any procedure.

Path resolution walks up from `__file__` to find the bundle root (the
directory containing `binaries.yaml`). When `common` is installed as a
wheel, `__file__` lives under `.venv/`, so we fall back to walking up
from `cwd` — the executor always runs procedures with cwd inside the
bundle.
"""

import hashlib
from pathlib import Path

import yaml


def _bundle_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "binaries.yaml").is_file():
            return parent
    for parent in [Path.cwd().resolve(), *Path.cwd().resolve().parents]:
        if (parent / "binaries.yaml").is_file():
            return parent
    raise FileNotFoundError("binaries.yaml not found above __file__ or cwd")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_binaries(phase, log):
    """Verify every artifact in `binaries.yaml` is present + hash-matches.

    The artifacts are committed to the repo, so this is purely a
    presence + integrity check — it confirms the deployer actually
    shipped the workspace-root files alongside the procedure.
    """
    root = _bundle_root()
    log.info(f"Bundle root: {root}")

    manifest_path = root / "binaries.yaml"
    with open(manifest_path) as f:
        manifest = yaml.safe_load(f)

    for name, artifact in manifest["artifacts"].items():
        blob = root / artifact["path"]
        if not blob.is_file():
            phase.fail(f"{name}: missing {blob}")
            return

        expected = artifact.get("sha256")
        actual = _sha256(blob)
        if expected and actual != expected:
            phase.fail(f"{name}: sha256 mismatch (expected {expected}, got {actual})")
            return

        size = blob.stat().st_size
        first_line = blob.read_text().splitlines()[0] if blob.suffix == ".txt" else ""
        log.info(
            f"{name}: ok ({size} bytes, sha256={actual[:12]}…)"
            + (f" first line: {first_line!r}" if first_line else "")
        )

    log.info("All binaries present and verified")


def write_summary(phase, log):
    """Generic summary phase — log a marker line. Real procedures override."""
    log.info("Procedure summary recorded")
