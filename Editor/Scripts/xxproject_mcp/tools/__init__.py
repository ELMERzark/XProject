"""Tool modules.

Importing this package side-effect-registers every tool. Bootstrap.py
calls ``import xxproject_mcp.tools`` after starting the dispatcher so
the registry is fully populated before the listener accepts requests.

Module order matters only for predictability of the initial
``list_tools`` output (alphabetical by module name → alphabetical by
tool name within module). Adding a new tool family = drop a new
module here and import it below.
"""
from . import meta       # noqa: F401 — registers ping, list_tools
from . import entity     # noqa: F401 — registers entity_create / destroy / etc.
from . import component  # noqa: F401 — registers component_add / set_property / etc.
from . import batch      # noqa: F401 — registers batch_run
from . import level      # noqa: F401 — registers level_info / open / save / create_new
from . import prefab     # noqa: F401 — registers prefab_instantiate / create_from_entities / delete_entities
from . import scene      # noqa: F401 — registers scene_query (V9.1 LLM context snapshot)
from . import asset      # noqa: F401 — registers asset_lookup (V9.9 polish)
