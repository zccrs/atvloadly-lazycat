# atvloadly-lazycat

LazyCat microserver (懒猫微服) packaging of [bitxeno/atvloadly](https://github.com/bitxeno/atvloadly)
— an Apple TV IPA sideloading tool. **Upstream license: AGPL-3.0** (see `LICENSE`); this repo
adds packaging only and does not modify upstream application source.

## What this repo does

- Tracks upstream **stable** releases every 6 hours (drafts/prereleases excluded), `workflow_dispatch` supported.
- Builds a Docker image `FROM bitxeno/atvloadly:<tag>` plus the LazyCat mDNS customization:
  private **D-Bus + Avahi inside the container**, `ZEROCONF_ENABLED=true`, host network.
  The host's services are never touched.
- CI smoke tests: D-Bus socket exists, `avahi-daemon --check`, homepage responds,
  `/api/scan/wireless` answers. CI has **no real Apple TV**, so no device discovery is claimed.
- Pushes the image to GHCR, publishes a GitHub Release with **LPK + SHA256SUMS + BUILD_INFO.md**,
  then downloads the assets back and verifies checksums.
- After a successful Release, automatically converts the image to the official registry
  (`copy-image`) and submits the LPK to the LazyCat store for review via the developer API
  (`LAZYCAT_TOKEN` Actions secret). **Submitted ≠ published**; review status is read back and monitored.
- An independent hourly **health-check** workflow inspects Actions conclusions and state:
  failed/cancelled/timed-out runs, >8h without a successful upstream check, or a seen upstream
  version whose build/store submission has not completed → one deduplicated issue
  (label `automation-health`) plus a visible status block on the latest Release page.
  An API failure is never reported as "no new release".

## Versioning

Release tags look like `v0.8.9-lzc.1`: `0.8.9` is the **upstream** version, `lzc.1` the
**LazyCat packaging revision** (increments only when a release actually succeeded).

State markers in `state.json` are independent: `last_seen_upstream`,
`last_successful_build`, `last_successful_submission`. A failure never advances the
corresponding marker, so the next scheduled run retries.

## Layout

- `packaging/` — Dockerfile (parameterized upstream tag), entrypoint, avahi config, LPK manifest template, icon
- `store/` — maintainable store listing material (zh/en infos, screenshots, changelog templates)
- `scripts/` — upstream check, LPK builder, store submission, health monitor, shared state machine
- `tests/` — unit tests for the state machine & health logic (`python -m unittest discover -s tests`)
- `.github/workflows/` — `upstream-check.yml`, `build-release.yml`, `health-check.yml`

## Install

Grab the `.lpk` from the latest Release. Installation requires the LazyCat developer-tools
channel on the target box; this pipeline never installs to any microserver and never touches
user data.