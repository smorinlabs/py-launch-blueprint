#!/usr/bin/env bash
# Zero-interleaving parallel check runner for consolidated CI hygiene phases.
# Usage: ci-run-parallel.sh <results-dir> -- <spec> [<spec> ...]
# Each <spec> has the form:  name|repro_cmd|shell_command
# Captures each check's output separately so logs never interleave, replays
# passing checks inside flat collapsed ::group:: blocks, prints failing checks
# uncollapsed with a local reproduction command, emits one concise ::error::
# annotation per failure, and writes TSV metadata for the job summary step.
set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo "usage: $0 <results-dir> -- <name|repro|cmd> ..." >&2
  exit 2
fi

results_dir="$1"
shift
if [ "${1:-}" = "--" ]; then
  shift
fi
if [ "$#" -eq 0 ]; then
  exit 0
fi

mkdir -p "$results_dir/logs"

now_ms() {
  python3 -c 'import time; print(int(time.monotonic() * 1000))'
}

max_jobs="${CI_PARALLEL_JOBS:-$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 4)}"
names=()
pids=()

idx=0
for spec in "$@"; do
  IFS='|' read -r name repro cmd <<< "$spec"
  names+=("$name")

  while [ "$(jobs -rp | wc -l | tr -d ' ')" -ge "$max_jobs" ]; do
    sleep 0.1
  done

  slug="$(printf '%s' "$name" | tr -cs 'A-Za-z0-9._-' '_')"
  log_file="$results_dir/logs/${idx}-${slug}.log"
  meta_file="$results_dir/${idx}-${slug}.tsv"
  (
    start_ms="$(now_ms)"
    rc=0
    bash -o pipefail -c "$cmd" > "$log_file" 2>&1 || rc=$?
    end_ms="$(now_ms)"
    dur_ms=$((end_ms - start_ms))
    printf '%s\t%s\t%s\t%s\t%s\n' "$name" "$rc" "$dur_ms" "$repro" "$log_file" > "$meta_file"
  ) &
  pids+=("$!")
  idx=$((idx + 1))
done

for pid in "${pids[@]}"; do
  wait "$pid" || true
done

gha_esc_data() {
  local s="$1"
  s="${s//%/%25}"
  s="${s//$'\r'/%0D}"
  s="${s//$'\n'/%0A}"
  printf '%s' "$s"
}

gha_esc_prop() {
  local s
  s="$(gha_esc_data "$1")"
  s="${s//:/%3A}"
  s="${s//,/%2C}"
  printf '%s' "$s"
}

failures=0
for i in "${!names[@]}"; do
  slug="$(printf '%s' "${names[$i]}" | tr -cs 'A-Za-z0-9._-' '_')"
  meta_file="$results_dir/${i}-${slug}.tsv"
  IFS=$'\t' read -r name rc dur_ms repro log_file < "$meta_file"
  dur_s="$(awk -v ms="$dur_ms" 'BEGIN { printf "%.1fs", ms / 1000 }')"

  if [ "$rc" -eq 0 ]; then
    printf '::group::PASS %s (%s)\n' "$name" "$dur_s"
    cat "$log_file"
    printf '::endgroup::\n'
  else
    failures=$((failures + 1))
    printf '\n==================== FAIL: %s (exit %s, %s) ====================\n' "$name" "$rc" "$dur_s"
    cat "$log_file"
    printf 'Local repro: %s\n' "$repro"
    printf '====================================================================\n\n'
    first_err="$(grep -m1 -E '(error|FAIL|fatal|Error)' "$log_file" || tail -n 1 "$log_file" || true)"
    msg="Check '${name}' failed (exit ${rc}, ${dur_s}). Reproduce locally: ${repro}"
    if [ -n "$first_err" ]; then
      msg="${msg}"$'\n'"${first_err}"
    fi
    printf '::error title=%s::%s\n' "$(gha_esc_prop "${name} failed")" "$(gha_esc_data "$msg")"
  fi
done

[ "$failures" -eq 0 ]
