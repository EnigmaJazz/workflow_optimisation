# Shared settings for the Q178 S0 reviewer-server probe (sourced by the other scripts). Throwaway; not a product file.
R="$HOME/.local/share/opencode-v2-reviewer-probe"
V2_BIN="$HOME/.local/share/opencode-v2/prefix/node_modules/.bin/opencode2"
MAIN_CONFIG="$HOME/.local/share/opencode-v2/config/opencode/opencode.json"
PORT=4198
PWFILE="$R/secrets/server-password"
LOCATION="$R/location"
probe_env() {
  env XDG_CONFIG_HOME="$R/config" XDG_DATA_HOME="$R/data" XDG_STATE_HOME="$R/state" XDG_CACHE_HOME="$R/cache" \
    HOME="$R/home" SQLITE_TMPDIR="$R/data/tmp" npm_config_cache="$R/cache/npm-cache" \
    OPENCODE_DISABLE_PROJECT_CONFIG=1 OPENCODE_DISABLE_CLAUDE_CODE=1 OPENCODE_DISABLE_AUTOUPDATE=1 "$@"
}
