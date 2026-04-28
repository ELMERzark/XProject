"""EBus contract governance for XXProject.



All module EBus interfaces are published through EngineIntegrationAgent.

Implementation agents may draft contracts, but they do not publish them directly.

"""

from __future__ import annotations



from dataclasses import dataclass, field

from enum import Enum

from typing import Mapping



EBUS_PUBLISHER_AGENT = "EngineIntegrationAgent"

EBUS_MAJOR_APPROVER_AGENT = "TechnicalDirectorAgent"





class EBusKind(str, Enum):

    REQUEST = "RequestBus"

    NOTIFICATION = "NotificationBus"

    EVENT = "EventBus"





class AddressPolicy(str, Enum):

    SINGLE = "Single"

    BY_ID = "ById"





class HandlerPolicy(str, Enum):

    SINGLE = "Single"

    MULTIPLE = "Multiple"





class EBusStatus(str, Enum):

    DRAFT = "draft"

    REVIEWED = "reviewed"

    APPROVED = "approved"

    PUBLISHED = "published"

    DEPRECATED = "deprecated"





@dataclass(frozen=True)

class EBusContractDraft:

    bus_name: str

    interface_name: str

    bus_kind: EBusKind

    owner_agent: str

    module: str

    header_path: str

    address_policy: AddressPolicy

    handler_policy: HandlerPolicy

    lifetime: str

    threading: str

    behavior_exposure: tuple[str, ...] = ()

    callers: tuple[str, ...] = ()

    implementers: tuple[str, ...] = ()

    example_call: str = ""

    status: EBusStatus = EBusStatus.DRAFT

    publisher_agent: str = EBUS_PUBLISHER_AGENT

    approver_agent: str = EBUS_PUBLISHER_AGENT

    notes: tuple[str, ...] = field(default_factory=tuple)



    def requires_major_approval(self) -> bool:

        cross_module = len(set(self.callers + self.implementers)) > 1

        global_multi_handler = self.address_policy == AddressPolicy.SINGLE and self.handler_policy == HandlerPolicy.MULTIPLE

        script_exposed = bool(self.behavior_exposure)

        return cross_module or global_multi_handler or script_exposed



    def with_review_result(self) -> "EBusContractDraft":

        approver = EBUS_MAJOR_APPROVER_AGENT if self.requires_major_approval() else EBUS_PUBLISHER_AGENT

        return EBusContractDraft(

            bus_name=self.bus_name,

            interface_name=self.interface_name,

            bus_kind=self.bus_kind,

            owner_agent=self.owner_agent,

            module=self.module,

            header_path=self.header_path,

            address_policy=self.address_policy,

            handler_policy=self.handler_policy,

            lifetime=self.lifetime,

            threading=self.threading,

            behavior_exposure=self.behavior_exposure,

            callers=self.callers,

            implementers=self.implementers,

            example_call=self.example_call,

            status=EBusStatus.REVIEWED,

            publisher_agent=self.publisher_agent,

            approver_agent=approver,

            notes=self.notes,

        )



    def to_dict(self) -> dict[str, object]:

        return {

            "bus_name": self.bus_name,

            "interface_name": self.interface_name,

            "bus_kind": self.bus_kind.value,

            "owner_agent": self.owner_agent,

            "publisher_agent": self.publisher_agent,

            "approver_agent": self.approver_agent,

            "module": self.module,

            "header_path": self.header_path,

            "address_policy": self.address_policy.value,

            "handler_policy": self.handler_policy.value,

            "lifetime": self.lifetime,

            "threading": self.threading,

            "behavior_exposure": list(self.behavior_exposure),

            "callers": list(self.callers),

            "implementers": list(self.implementers),

            "example_call": self.example_call,

            "status": self.status.value,

            "requires_major_approval": self.requires_major_approval(),

            "notes": list(self.notes),

        }





class EBusContractRegistry:

    """In-memory registry used by the MAF workflow layer.



    The durable source can later become JSON/YAML under maf/mcp or a project DB.

    """



    def __init__(self) -> None:

        self._contracts: dict[str, EBusContractDraft] = {}



    def submit_draft(self, draft: EBusContractDraft) -> EBusContractDraft:

        self._validate(draft)

        reviewed = draft.with_review_result()

        self._contracts[reviewed.bus_name] = reviewed

        return reviewed



    def get(self, bus_name: str) -> EBusContractDraft:

        return self._contracts[bus_name]



    def all(self) -> tuple[EBusContractDraft, ...]:

        return tuple(self._contracts.values())



    @staticmethod

    def _validate(draft: EBusContractDraft) -> None:

        if draft.publisher_agent != EBUS_PUBLISHER_AGENT:

            raise ValueError("EBus contracts must be published through EngineIntegrationAgent.")

        if not draft.bus_name.endswith("Bus"):

            raise ValueError("bus_name should end with 'Bus'.")

        if not draft.header_path.endswith((".h", ".hpp")):

            raise ValueError("header_path must point to a C++ header.")

        if draft.bus_kind == EBusKind.REQUEST and draft.handler_policy == HandlerPolicy.MULTIPLE:

            raise ValueError("RequestBus with Multiple handlers needs explicit aggregation design before registration.")





def draft_from_mapping(data: Mapping[str, object]) -> EBusContractDraft:

    return EBusContractDraft(

        bus_name=str(data["bus_name"]),

        interface_name=str(data["interface_name"]),

        bus_kind=EBusKind(str(data["bus_kind"])),

        owner_agent=str(data["owner_agent"]),

        module=str(data["module"]),

        header_path=str(data["header_path"]),

        address_policy=AddressPolicy(str(data["address_policy"])),

        handler_policy=HandlerPolicy(str(data["handler_policy"])),

        lifetime=str(data.get("lifetime", "runtime")),

        threading=str(data.get("threading", "main_thread")),

        behavior_exposure=tuple(data.get("behavior_exposure", ()) or ()),

        callers=tuple(data.get("callers", ()) or ()),

        implementers=tuple(data.get("implementers", ()) or ()),

        example_call=str(data.get("example_call", "")),

        notes=tuple(data.get("notes", ()) or ()),

    )

