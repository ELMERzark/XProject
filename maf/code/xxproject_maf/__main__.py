"""``python -m xxproject_maf <args>`` entrypoint.

Lets users invoke MAF without first installing it as a console script:

    set PYTHONPATH=g:\\AXX\\O3DE\\Projects\\XXProject\\maf\\code
    python -m xxproject_maf status
    python -m xxproject_maf add "feature text"
    python -m xxproject_maf run

Equivalent to (and shorter than) the inline ``python -c "import sys; ..."``
form most session bootstrap snippets used previously.
"""
from __future__ import annotations

import sys

from xxproject_maf.cli.main import main


if __name__ == "__main__":
    sys.exit(main())
