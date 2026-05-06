# Framework Monorepo

![Cover](cover.png)

Multi-procedure repo with shared phases via a uv workspace.

## What's Inside

- `pyproject.toml`: declares the uv workspace at the repo root
- `libs/common/`: shared phases (`verify_binaries`, `write_summary`) reused across procedures
- `binaries.yaml` + `binaries/`: in-repo firmware blobs with `sha256` integrity checks
- `procedures/ft_device_a/` and `procedures/ft_device_b/`: two example procedures, each its own uv package
- `scripts/smoke_test.py`: imports both procedures and runs `verify_binaries` + each procedure's `self_test` locally

## Get Started

1. Sign up for a free TofuPilot account at [tofupilot.app](https://www.tofupilot.app/auth/signup).
2. Open the **New Procedure** flow in the dashboard and clone this template.
3. In the dashboard, set each procedure's **root directory** to its subdir (e.g. `procedures/ft_device_a`). The deployer `cd`s in, walks up to find the workspace root, and ships the whole tree so shared libs and binaries stay reachable at runtime.
4. Follow the dashboard's instructions to set up a station and run the procedure.

For deeper guides, see the [TofuPilot docs](https://www.tofupilot.com/docs/framework).

## Structure

```
.
├── pyproject.toml           # uv workspace root
├── uv.lock
├── binaries.yaml            # inventory of in-repo blobs (path + sha256)
├── binaries/fw/             # firmware blobs, committed
├── libs/common/             # shared phases (verify_binaries, write_summary)
├── procedures/
│   ├── ft_device_a/         # one procedure = one workspace member
│   │   ├── pyproject.toml   # depends on `common`
│   │   ├── procedure.yaml
│   │   └── phases/          # procedure-specific phases
│   └── ft_device_b/
└── scripts/smoke_test.py
```

## How it works

The deployer builds one bundle per procedure but ships the **whole workspace tree**. So `common`, `binaries.yaml`, and `binaries/` all sit alongside `procedures/<name>/` at runtime.

`common.phases:verify_binaries` finds the workspace root by walking up from `__file__` (or `cwd`, when installed as a wheel) until it sees `binaries.yaml`. It then checks every blob listed in the manifest exists and matches its `sha256`. No network calls — the blobs are in the repo.

## Running locally

```bash
uv sync --frozen
uv run python scripts/smoke_test.py
```

The smoke test imports both procedures, runs `verify_binaries` + each procedure's `self_test`, and asserts they resolve to the same workspace root.

## Migrating an existing repo

Six things to change, in roughly the order they bite during a build:

**1. Add a workspace root.** Create a top-level `pyproject.toml`:

```toml
[tool.uv.workspace]
members = ["procedures/*", "libs/*"]
```

Without this, the deployer ships only the procedure subdir — the shared lib and `binaries.yaml` disappear at runtime.

**2. Set each procedure's root directory in the dashboard.** Otherwise the deployer builds at the repo root and fails.

**3. Make `[project].name` unique per procedure.** If every `pyproject.toml` says `name = "procedure"`, uv refuses to lock the workspace. Rename to e.g. `ft-device-a`, `ft-device-b`.

**4. Extract shared phases into `libs/common/`.** Each procedure declares it as a workspace dep:

```toml
dependencies = ["common"]

[tool.uv.sources]
common = { workspace = true }
```

Reference shared phases from `procedure.yaml` as `common.phases:verify_binaries`.

**5. Anchor file lookups on `__file__`, not a fixed parent count.** This:

```python
_REPO_ROOT = Path(__file__).parent.parent.parent  # fragile
```

…breaks when the layout shifts. Walk up to a marker file instead — see `libs/common/common/phases.py:_bundle_root` for the pattern (with a `cwd` fallback for when `__file__` is under `.venv/`).

**6. Commit `uv.lock` at the workspace root.** The deployer can generate one, but you'll get a warning and non-reproducible versions. Procedure-level `uv.lock` files become redundant.
