#!/usr/bin/env bash
set -euo pipefail

# Keep this file in sync with run_maf.bat.
MAF_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
MAF_CONFIG="${MAF_ROOT}/run_maf.env"

if [[ -z "${MAF_PYTHON:-}" && -z "${MAF_VENV_DIR:-}" && -f "${MAF_CONFIG}" ]]; then
    while IFS='=' read -r key value || [[ -n "${key}" ]]; do
        value="${value%$'\r'}"
        case "${key}" in
            ""|\#*) continue ;;
            MAF_PYTHON)
                MAF_PYTHON="${value}"
                ;;
            MAF_VENV_DIR)
                MAF_VENV_DIR="${value}"
                ;;
        esac
    done < "${MAF_CONFIG}"
fi

if [[ -n "${MAF_PYTHON:-}" ]]; then
    MAF_PY="${MAF_PYTHON}"
elif [[ -n "${MAF_VENV_DIR:-}" ]]; then
    MAF_PY="${MAF_VENV_DIR%/}/bin/python"
else
    MAF_PY="../maf_venv/bin/python"
fi

if [[ "${MAF_PY}" != /* ]]; then
    MAF_PY="${MAF_ROOT}/${MAF_PY}"
fi

if [[ ! -x "${MAF_PY}" ]]; then
    echo "MAF python not found or not executable: ${MAF_PY}" >&2
    echo "Set MAF_PYTHON or MAF_VENV_DIR in the environment, or copy run_maf.env.example to run_maf.env." >&2
    exit 1
fi

exec "${MAF_PY}" -B "${MAF_ROOT}/code/run_workflow.py" "$@"
