#!/usr/bin/env bash
# Run an OpenCode V2 CLI command against the probe roots, e.g. `./login.sh auth login` for the Google sign-in.
set -euo pipefail
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; source "$D/env.sh"
probe_env "$V2_BIN" "$@"
