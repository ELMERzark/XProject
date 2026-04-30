#!/usr/bin/env bash
# MAF V2 Linux/macOS starter.
# Reads run_maf.env (if present) -> probes maf_venv -> forwards to xxproject_maf.cli.main.
# Hard constraints: ADR-001 (no git push) / ADR-002 (centralized paths) / ADR-008 (utf-8 + crlf).

set -e

MAF_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MAF_CONFIG="${MAF_ROOT}/run_maf.env"

# Honor process-level env first; fall back to run_maf.env if neither MAF_PYTHON nor MAF_VENV_DIR set.
if [[ -z "${MAF_PYTHON}" && -z "${MAF_VENV_DIR}" && -f "${MAF_CONFIG}" ]]; then
    while IFS='=' read -r key val; do
        [[ -z "${key}" || "${key:0:1}" == "#" ]] && continue
        case "${key}" in
            MAF_PYTHON)        export MAF_PYTHON="${val}" ;;
            MAF_VENV_DIR)      export MAF_VENV_DIR="${val}" ;;
            MAF_ENGINE_ROOT)   export MAF_ENGINE_ROOT="${val}" ;;
            MAF_PROJECT_ROOT)  export MAF_PROJECT_ROOT="${val}" ;;
            MAF_LOG_LEVEL)     export MAF_LOG_LEVEL="${val}" ;;
        esac
    done < "${MAF_CONFIG}"
fi

# Resolve Python interpreter.
if [[ -n "${MAF_PYTHON}" ]]; then
    MAF_PY="${MAF_PYTHON}"
elif [[ -n "${MAF_VENV_DIR}" ]]; then
    if [[ -f "${MAF_VENV_DIR}/Scripts/python.exe" ]]; then
        MAF_PY="${MAF_VENV_DIR}/Scripts/python.exe"
    else
        MAF_PY="${MAF_VENV_DIR}/bin/python"
    fi
else
    MAF_PY="${MAF_ROOT}/../maf_venv/bin/python"
fi

if [[ ! -e "${MAF_PY}" ]]; then
    echo "[maf] ERROR: python interpreter not found: ${MAF_PY}" >&2
    echo >&2
    echo "Either:" >&2
    echo "  1. Set MAF_PYTHON in environment or in run_maf.env, or" >&2
    echo "  2. Set MAF_VENV_DIR pointing at a venv root, or" >&2
    echo "  3. Place a venv at ../maf_venv/ relative to this script." >&2
    echo >&2
    echo "See docs/adr/ADR-002_engine_paths.md for path conventions." >&2
    exit 1
fi

export MAF_ENGINE_ROOT="${MAF_ENGINE_ROOT:-g:/AXX/O3DE/o3de}"
export MAF_PROJECT_ROOT="${MAF_PROJECT_ROOT:-g:/AXX/O3DE/Projects/XXProject}"
export MAF_LOG_LEVEL="${MAF_LOG_LEVEL:-INFO}"

# Make the maf/code/ folder importable so ``-m xxproject_maf.cli.main`` works
# without installing the package. Preserve any existing PYTHONPATH.
if [[ -n "${PYTHONPATH}" ]]; then
    export PYTHONPATH="${MAF_ROOT}/code:${PYTHONPATH}"
else
    export PYTHONPATH="${MAF_ROOT}/code"
fi

exec "${MAF_PY}" -B -m xxproject_maf.cli.main "$@"
