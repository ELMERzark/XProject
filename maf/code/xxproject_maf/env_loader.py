"""Environment loading helpers for XXProject MAF runtime."""

from __future__ import annotations



import os

from pathlib import Path



CODE_ROOT = Path(__file__).resolve().parents[1]

MAF_ROOT = CODE_ROOT.parent

PROJECT_ROOT = MAF_ROOT.parent



DEFAULT_ENV_FILES = (

    CODE_ROOT / ".env",

    MAF_ROOT / ".env",

    PROJECT_ROOT / ".env",

)





def parse_env_file(path: Path) -> dict[str, str]:

    values: dict[str, str] = {}

    if not path.exists():

        return values

    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():

        line = raw_line.strip()

        if not line or line.startswith("#"):

            continue

        if line.startswith("export "):

            line = line[len("export ") :].strip()

        if "=" not in line:

            continue

        key, value = line.split("=", 1)

        key = key.strip()

        value = value.strip().strip('"').strip("'")

        if key:

            values[key] = value

    return values





def load_env_files(env_file: str | Path | None = None, *, override: bool = False) -> list[Path]:

    """Load env files before MAF clients are created.



    Explicit ``env_file`` is loaded first. Default files are then loaded from

    ``maf/code/.env``, ``maf/.env``, and the project root ``.env``.

    Existing process environment variables win unless ``override`` is true.

    """



    candidates: list[Path] = []

    if env_file:

        candidates.append(Path(env_file))

    candidates.extend(DEFAULT_ENV_FILES)



    loaded: list[Path] = []

    seen: set[Path] = set()

    for path in candidates:

        resolved = path.resolve()

        if resolved in seen or not resolved.exists():

            continue

        seen.add(resolved)

        for key, value in parse_env_file(resolved).items():

            if override or key not in os.environ:

                os.environ[key] = value

        loaded.append(resolved)

    return loaded