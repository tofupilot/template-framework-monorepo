"""Smoke test: simulate the runtime that calls each procedure's phases.

Runs both procedures' shared `common.phases:verify_binaries` and the
procedure-local `phases.self_test:run_self_test`. Verifies that:

1. `common.phases` is importable from each procedure's working directory
2. `_bundle_root()` resolves to the workspace root from each procedure
3. `binaries.yaml` is read correctly and committed blobs are present
4. Each procedure's local `self_test` is also importable and runs
"""

from __future__ import annotations

import os
import sys
import logging
from pathlib import Path


class _FakePhase:
    def __init__(self):
        self.failed = False
        self.fail_reason = None

    def fail(self, reason):
        self.failed = True
        self.fail_reason = reason


class _FakeMeasurements:
    def __init__(self):
        self._values = {}

    def __setattr__(self, name, value):
        if name == "_values":
            super().__setattr__(name, value)
        else:
            self._values[name] = value


def _run_one(procedure_dir: Path, *, expected_root: Path) -> None:
    print(f"\n=== {procedure_dir.name} ===")

    original_cwd = Path.cwd()
    original_path = list(sys.path)
    os.chdir(procedure_dir)
    sys.path.insert(0, str(procedure_dir))

    try:
        for mod in list(sys.modules):
            if mod == "phases" or mod.startswith("phases."):
                del sys.modules[mod]

        from common import phases as common_phases  # noqa: PLC0415
        from phases import self_test  # noqa: PLC0415

        assert common_phases._bundle_root() == expected_root, (
            f"bundle root mismatch: got {common_phases._bundle_root()}, "
            f"expected {expected_root}"
        )

        log = logging.getLogger(procedure_dir.name)
        logging.basicConfig(level=logging.INFO, format="  [%(name)s] %(message)s")

        phase = _FakePhase()
        common_phases.verify_binaries(phase, log)
        assert not phase.failed, f"verify_binaries failed: {phase.fail_reason}"

        measurements = _FakeMeasurements()
        self_test.run_self_test(phase, measurements, log)
        assert not phase.failed, f"self_test failed: {phase.fail_reason}"
        print(f"  self_test measurements: {measurements._values}")

        common_phases.write_summary(phase, log)
        assert not phase.failed, f"write_summary failed: {phase.fail_reason}"
    finally:
        os.chdir(original_cwd)
        sys.path[:] = original_path


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    procedures = repo_root / "procedures"
    assert (repo_root / "binaries.yaml").is_file(), "run from repo root"

    for procedure in sorted(procedures.iterdir()):
        if not procedure.is_dir():
            continue
        _run_one(procedure, expected_root=repo_root)

    print("\nAll procedures passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
