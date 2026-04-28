#!/usr/bin/env bash
set -euo pipefail

# Keep this file in sync with run_maf.bat.
MAF_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
MAF_PY="${MAF_ROOT}/../maf_venv/bin/python"

if [[ ! -x "${MAF_PY}" ]]; then
    echo "maf_venv python not found or not executable: ${MAF_PY}" >&2
    exit 1
fi

exec "${MAF_PY}" -B "${MAF_ROOT}/code/run_workflow.py" "$@"
