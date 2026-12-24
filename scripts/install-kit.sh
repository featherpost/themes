#!/usr/bin/env bash
# Installs fpost-theme from the Featherpost commit in scripts/featherpost-ref,
# the one CI uses. Needs Rust (https://rustup.rs).
set -euo pipefail
ref=$(<"$(dirname "$0")/featherpost-ref")
cargo install --locked --force --git https://github.com/featherpost/featherpost --rev "$ref" fp-theme-kit
