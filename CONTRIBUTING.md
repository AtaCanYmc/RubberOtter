# Contributing to RubberOtter

This document defines the commit convention, local environment setup, verification commands, and pull request checklist for RubberOtter.

Control PWA and Capacitor mobile contributions belong in [AtaCanYmc/RubberDeck](https://github.com/AtaCanYmc/RubberDeck).

## Code of Conduct

All contributors must follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Conventional Commits

RubberOtter enforces Conventional Commits 1.0.0. Release Please generates `CHANGELOG.md`, bumps versions across `version.txt`, `python/pyproject.toml`, `python/rubberotter/__init__.py`, and `site/index.html`, and publishes GitHub Releases and PyPI packages from commit types.

Format:

```text
<type>(<scope>): <subject>
```

### Allowed Types

- `feat`: New firmware command, SDK capability, CLI option, or flasher feature.
- `fix`: Bug fix in firmware, Python package, or static flasher site.
- `docs`: Documentation updates.
- `refactor`: Structural code change without behavior change.
- `perf`: Memory, parsing, or transport performance improvement.
- `test`: Test additions or updates.
- `ci`: GitHub Actions workflow or release automation updates.
- `chore`: Maintenance and dependency updates.

### Scopes

- `firmware`: ATmega32U4 C++ firmware in `firmware/`.
- `python`: `rubberotter` Python SDK, CLI, and MCP server in `python/`.
- `site`: Static Caterina 1200 bps Web Serial Flasher in `site/`.
- `protocol`: RubberOtter v1 framing and command specification in `docs/`.
- `security`: Security fixes and CodeQL remediations.

Examples:

```text
feat(firmware): add relative mouse wheel packet parsing
fix(python): handle Bleak disconnect during macro execution
docs(site): update Caterina 1200 bps reset instructions
```

## Local Development Setup

### Prerequisites

- Python 3.10+
- PlatformIO Core CLI (`pio` or `platformio`) for ATmega32U4 firmware builds

### Setup and Verification Commands

```bash
git clone https://github.com/AtaCanYmc/RubberOtter.git
cd RubberOtter

# Create virtualenv and install Python dependencies in editable mode
make install

# Run Python SDK, CLI, REST API, and MCP unit tests
make test

# Compile ATmega32U4 firmware across PlatformIO environments
make build-firmware
```

## Pull Request Checklist

1. Branch from `main` using a descriptive name such as `feat/avr109-hex-stream` or `fix/ble-reconnect`.
2. Run `make test` and verify all Python unit tests pass.
3. Run `cd firmware && platformio run` when modifying C++ firmware files.
4. Keep documentation free of placeholder values, dead URLs, and unverified claims.
5. Open a pull request targeting `main` and confirm all GitHub Actions checks pass.

## Auto-merge

`.github/workflows/auto-merge.yml` turns on squash auto-merge for:

- Dependabot minor and patch updates. Major updates wait for a maintainer.
- Pull requests from a branch in this repository that carry the `automerge` label. Removing the label turns auto-merge off again.

GitHub then merges once every check required by the `main` ruleset passes. Checks that are not in the ruleset, such as the site tests and Lighthouse, do not hold a merge back, so confirm those before adding the label. Release Please pull requests are never auto-merged, because merging one publishes a release.

### Token setup (maintainers)

The workflow uses a fine-grained personal access token stored as `AUTOMERGE_TOKEN`. Limit it to this repository, with read and write access to **Contents**, **Pull requests** and **Workflows**. Dependabot runs read a separate secret store, so save it in both:

```bash
gh secret set AUTOMERGE_TOKEN
gh secret set AUTOMERGE_TOKEN --app dependabot
```

Without it, the workflow falls back to `GITHUB_TOKEN`, which has three limits: it cannot merge changes to workflow files, its merges do not start the release and deployment workflows, and pull requests that fall behind `main` have to be updated by hand.
