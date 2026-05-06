# Framework Monorepo

![Cover](cover.png)

Multi-procedure repo with shared phases via a uv workspace.

## What's Inside

- `pyproject.toml`: declares the uv workspace at the repo root
- `libs/common/`: shared phases (`verify_binaries`, `write_summary`) reused across procedures
- `binaries.yaml` + `binaries/`: in-repo firmware blobs with `sha256` integrity checks
- `procedures/ft_device_a/` and `procedures/ft_device_b/`: two example procedures, each its own uv package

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
└── procedures/
    ├── ft_device_a/         # one procedure = one workspace member
    │   ├── pyproject.toml   # depends on `common`
    │   ├── procedure.yaml
    │   └── phases/          # procedure-specific phases
    └── ft_device_b/
```

## How it works

The deployer builds one bundle per procedure but ships the **whole workspace tree**. So `common`, `binaries.yaml`, and `binaries/` all sit alongside `procedures/<name>/` at runtime.

`common.phases:verify_binaries` finds the workspace root by walking up from `__file__` (or `cwd`, when installed as a wheel) until it sees `binaries.yaml`. It then checks every blob listed in the manifest exists and matches its `sha256`. No network calls — the blobs are in the repo.
