"""Pytest config — adds the Editor/Scripts/ parent to sys.path so the
``xxproject_mcp`` package imports cleanly from outside Editor.

Run from the project root:

    pytest Editor/Scripts/xxproject_mcp/tests/

Or from anywhere if ``PYTHONPATH`` already includes
``Editor/Scripts/`` (which it does inside Editor itself).
"""
from __future__ import annotations

import sys
from pathlib import Path

# Editor/Scripts/ → so ``import xxproject_mcp`` resolves.
_PKG_PARENT = Path(__file__).resolve().parents[2]
if str(_PKG_PARENT) not in sys.path:
    sys.path.insert(0, str(_PKG_PARENT))


import pytest

from xxproject_mcp import _azlmbr_shim
from xxproject_mcp.registry import _reset_for_tests as _reset_registry


@pytest.fixture(autouse=True)
def isolate_registry():
    """Each test gets a clean tool registry. Tests that want the real
    tool surface re-import the tool modules explicitly."""
    _reset_registry()
    yield
    _reset_registry()


@pytest.fixture
def fake_azlmbr():
    """Inject a stub ``azlmbr`` module so entity/component tools can run
    without Editor. The stub records calls so tests can assert the
    right bus + method was hit."""
    stub = _build_fake_azlmbr()
    _azlmbr_shim.set_for_tests(stub)
    yield stub
    _azlmbr_shim.reset_for_tests()


def _build_fake_azlmbr():
    """Tiny fake — only the bits our tools use. Each call goes through
    a recorder so tests can introspect."""

    class _Bus:
        Broadcast = "Broadcast"
        Event = "Event"

    class _EntityId:
        def __init__(self, value: int = 0) -> None:
            self._v = int(value)
        def IsValid(self) -> bool:    # noqa: N802
            return self._v != 0
        def ToString(self) -> str:    # noqa: N802
            return str(self._v)
        def __int__(self) -> int:
            return self._v
        def __repr__(self) -> str:
            return f"FakeEntityId({self._v})"

    class _Vector3:
        def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
            self.x, self.y, self.z = float(x), float(y), float(z)
        def __repr__(self) -> str:
            return f"FakeVec3({self.x}, {self.y}, {self.z})"

    # V9.8 fakes for the type-coercion path.
    class _Quaternion:
        def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0, w: float = 1.0) -> None:
            self.x, self.y, self.z, self.w = float(x), float(y), float(z), float(w)
        def __repr__(self) -> str:
            return f"FakeQuat({self.x}, {self.y}, {self.z}, {self.w})"

    class _Color:
        def __init__(self, r: float = 0.0, g: float = 0.0, b: float = 0.0, a: float = 1.0) -> None:
            self.r, self.g, self.b, self.a = float(r), float(g), float(b), float(a)
        def __repr__(self) -> str:
            return f"FakeColor(r={self.r}, g={self.g}, b={self.b}, a={self.a})"

    class _Uuid:
        """V10.2 M4: az.math.Uuid() default-constructed = zero uuid;
        used as the ``defaultUuid`` argument to GetAssetIdByPath."""
        def __init__(self) -> None:
            self.value = "00000000-0000-0000-0000-000000000000"
        def __repr__(self) -> str:
            return f"FakeUuid({self.value})"

    class _AssetId:
        def __init__(self, uuid_str: str = "", sub_id: int = 0) -> None:
            self.uuid = str(uuid_str)
            self.sub_id = int(sub_id)
        def is_valid(self) -> bool:
            # AZ::AssetId.is_valid() — non-empty UUID counts.
            return bool(self.uuid and self.uuid != "00000000-0000-0000-0000-000000000000")
        def IsValid(self) -> bool:
            return self.is_valid()
        def ToString(self) -> str:
            return f"{{{self.uuid}}}:{self.sub_id}"
        def __repr__(self) -> str:
            return f"FakeAssetId({{{self.uuid}}}:{self.sub_id})"

    class _Recorder:
        """Records every (bus, method, args) call. Tests pop entries
        to assert the underlying engine call shape."""
        def __init__(self) -> None:
            self.calls: list[tuple[str, str, tuple]] = []
            self._next_eid = 100   # entity_create returns rising ids

        def _record(self, bus: str, dispatch: str, method: str, *args):
            self.calls.append((bus, method, args))
            # Synthetic returns for the calls our tools rely on. Names below
            # match the *actually-Python-bound* methods (verified from
            # O3DE source 2026-05-01), NOT what we initially guessed.
            if method in ("CreateNewEntity", "CreateNewEntityAtPosition"):
                self._next_eid += 1
                return _EntityId(self._next_eid)
            if method in ("SetName", "SetParent", "SetWorldTranslation",
                          "DeleteEntityById", "RemoveComponents"):
                return None
            if method == "GetCurrentLevelEntityId":
                return _EntityId(1)   # synthetic root for hierarchy walks
            if method == "GetChildren":
                return []   # leaf-only for default tests; specific tests can monkeypatch
            if method == "GetParent":
                # Default = invalid (top-level / root). Tests that drive a
                # hierarchy override _record to return real parents.
                return _EntityId(0)
            if method == "GetName":
                return "fake_name"
            if method == "FindComponentTypeIdsByEntityType":
                # Return one valid type id per requested name. Tests that
                # need per-name distinct ids monkeypatch this.
                names = args[0] if args else []
                return [_EntityId(0xC0FFEE) for _ in names]
            if method == "BuildComponentTypeNameListByEntityType":
                # Wide list — tests asserting the "all types" path see
                # several to choose from.
                return ["MeshComponent", "TransformComponent", "LightComponent",
                        "ScriptComponent", "RigidBodyComponent", "CameraComponent"]
            if method == "HasComponentOfType":
                # Default = component not present; tests that want a
                # specific entity to have a specific component override
                # this via monkeypatch.
                return False
            if method == "GetWorldTranslation":
                return _Vector3(0.0, 0.0, 0.0)
            if method == "GetWorldRotation":
                return _Vector3(0.0, 0.0, 0.0)
            if method == "GetWorldUniformScale":
                return 1.0
            if method in ("AddComponentsOfType", "GetComponentsOfType",
                          "SetComponentProperty", "GetComponentProperty",
                          "InstantiatePrefab", "CreatePrefabInMemory",
                          "DeleteEntitiesAndAllDescendantsInInstance"):
                # Wrap in a fake AZ::Outcome
                class _Outcome:
                    def __init__(self, ok: bool, value, err: str = "") -> None:
                        self._ok, self._v, self._err = ok, value, err
                    def IsSuccess(self) -> bool: return self._ok    # noqa: N802
                    def GetValue(self):    return self._v           # noqa: N802
                    def GetError(self):    return self._err         # noqa: N802
                if method == "AddComponentsOfType":
                    return _Outcome(True, [_EntityId(0xCA75)])
                if method == "GetComponentsOfType":
                    # V9.5: returns list of EntityComponentIdPair-like
                    # objects (we use _EntityId as a stand-in handle).
                    # Empty list when type isn't on this entity (the fake
                    # default — tests override per-entity for richer cases).
                    return _Outcome(True, [_EntityId(0xCA75)])
                if method == "InstantiatePrefab":
                    self._next_eid += 1
                    return _Outcome(True, _EntityId(self._next_eid))
                if method == "CreatePrefabInMemory":
                    self._next_eid += 1
                    return _Outcome(True, _EntityId(self._next_eid))
                if method == "DeleteEntitiesAndAllDescendantsInInstance":
                    return _Outcome(True, None)
                return _Outcome(True, "fake_value")
            if method == "BuildComponentPropertyList":
                return ["Configuration.AttackDamage", "Configuration.MaxHealth"]
            if method == "FindComponentTypeNames":
                return ["MeshComponent", "TransformComponent", "CombatComponent"]
            # V9.9: AssetCatalogRequestBus
            if method == "GetAssetInfoById":
                # Returns _AssetInfo or None depending on whether the
                # AssetId looks "real". Tests override for specific cases.
                aid = args[0] if args else None
                # Default fake: return AssetInfo claiming this is a Model
                # asset at a fake path. Tests overriding HasComponentOfType
                # style can replace per-test.
                fake_info = type("_FakeAssetInfo", (), {})()
                fake_info.assetId = aid
                # Default assetType uuid sentinel — tests can patch
                fake_info.assetType = type("_FakeUuid", (), {
                    "ToString": lambda self: "{11111111-2222-3333-4444-555555555555}",
                })()
                fake_info.relativePath = "fake/path/to/asset.azmodel"
                fake_info.sizeBytes = 12345
                return fake_info
            if method == "GetAssetTypeByDisplayName":
                # Returns a Uuid-like object whose ToString matches
                # only when name == "Model" (default test invariant).
                name = args[0] if args else ""
                if name == "Model":
                    return type("_FakeUuid", (), {
                        "ToString": lambda self: "{11111111-2222-3333-4444-555555555555}",
                    })()
                return type("_FakeUuid", (), {
                    "ToString": lambda self: f"{{deadbeef-0000-0000-0000-{hash(name) & 0xFFFFFFFFFFFF:012x}}}",
                })()
            if method == "GetAssetPathById":
                return "fake/path/to/asset.azmodel"
            if method == "GetAssetIdByPath":
                # Test fakes — return a stand-in valid AssetId
                return type("_FakeAssetId", (), {
                    "is_valid": lambda self: True,
                    "ToString": lambda self: "{0CD745C0-6AA8-569A-A68A-73A3270986C4}:42",
                })()
            return None

    class _ToolsApplicationBus:
        @staticmethod
        def __call__(dispatch, method, *args):
            return _stub.recorder._record("ToolsApplicationRequestBus", dispatch, method, *args)

    class _EditorEntityAPIBus:
        @staticmethod
        def __call__(dispatch, method, *args):
            return _stub.recorder._record("EditorEntityAPIBus", dispatch, method, *args)

    class _EditorEntityInfoBus:
        @staticmethod
        def __call__(dispatch, method, *args):
            return _stub.recorder._record("EditorEntityInfoRequestBus", dispatch, method, *args)

    class _EditorComponentAPIBus:
        @staticmethod
        def __call__(dispatch, method, *args):
            return _stub.recorder._record("EditorComponentAPIBus", dispatch, method, *args)

    class _TransformBus:
        @staticmethod
        def __call__(dispatch, method, *args):
            return _stub.recorder._record("TransformBus", dispatch, method, *args)

    class _PrefabPublicBus:
        @staticmethod
        def __call__(dispatch, method, *args):
            return _stub.recorder._record("PrefabPublicRequestBus", dispatch, method, *args)

    class _AssetCatalogBus:    # V9.9
        @staticmethod
        def __call__(dispatch, method, *args):
            return _stub.recorder._record("AssetCatalogRequestBus", dispatch, method, *args)

    class _EntityType:
        Game = "Game"

    class _LegacyGeneral:
        # Tests can monkeypatch these to simulate "level loaded" / "no level".
        _level_name = ""
        _level_path = ""
        # Mutation tracking — last call args (None = never called).
        _last_open: str | None = None
        _last_save: bool = False
        _last_create: tuple | None = None
        @classmethod
        def get_current_level_name(cls) -> str: return cls._level_name
        @classmethod
        def get_current_level_path(cls) -> str: return cls._level_path
        @classmethod
        def open_level_no_prompt(cls, name: str) -> bool:
            cls._last_open = name; cls._level_name = name; return True
        @classmethod
        def save_level(cls) -> bool:
            cls._last_save = True; return True
        @classmethod
        def create_level_no_prompt(cls, template, name, res, unit, terrain_tex_size, terrain) -> int:
            # V10 fix: real engine binding takes 6 params -- terrain_tex_size
            # was missing from the tool call until 137ec77, which made the
            # binding return None. Conftest signature now matches.
            cls._last_create = (template, name, res, unit, terrain_tex_size, terrain)
            cls._level_name = name
            return 0   # 0 == success

    class _Stub:
        def __init__(self) -> None:
            self.recorder = _Recorder()

            class entity:
                EntityId = _EntityId
                EntityType = _EntityType
            class math:
                Vector3 = _Vector3
                Quaternion = _Quaternion
                Color = _Color
                Uuid = _Uuid    # V10.2 M4
            class asset:
                AssetId = _AssetId
                AssetCatalogRequestBus = _AssetCatalogBus()
            class bus:
                Broadcast = _Bus.Broadcast
                Event = _Bus.Event
            class editor:
                ToolsApplicationRequestBus = _ToolsApplicationBus()
                EditorEntityAPIBus = _EditorEntityAPIBus()
                EditorEntityInfoRequestBus = _EditorEntityInfoBus()
                EditorComponentAPIBus = _EditorComponentAPIBus()
            class components:
                TransformBus = _TransformBus()

            class prefab:
                PrefabPublicRequestBus = _PrefabPublicBus()

            class legacy:
                general = _LegacyGeneral

            self.entity = entity
            self.math = math
            self.asset = asset
            self.bus = bus
            self.editor = editor
            self.components = components
            self.prefab = prefab
            self.legacy = legacy

    _stub = _Stub()
    return _stub
