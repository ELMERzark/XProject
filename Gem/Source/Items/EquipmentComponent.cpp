#include "EquipmentComponent.h"

#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Component/EntityId.h>
#include <XXProject/InventoryBus.h>
#include <XXProject/ItemBus.h>

namespace XXProject
{
    void EquipmentComponent::Init()
    {
        // Default slot names if not configured
        if (m_slotNames.empty())
        {
            m_slotNames.push_back("Weapon");
            m_slotNames.push_back("Shield");
            m_slotNames.push_back("Helmet");
            m_slotNames.push_back("Armor");
            m_slotNames.push_back("Accessory");
        }
    }

    void EquipmentComponent::Activate()
    {
        EquipmentRequestBus::Handler::BusConnect(GetEntityId());
    }

    void EquipmentComponent::Deactivate()
    {
        EquipmentRequestBus::Handler::BusDisconnect();
    }

    void EquipmentComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<EquipmentComponent, AZ::Component>()
                ->Version(1)
                ->Field("SlotNames", &EquipmentComponent::m_slotNames)
                ->Field("EquippedSlots", &EquipmentComponent::m_equippedSlots);

            if (auto* editContext = serializeContext->GetEditContext())
            {
                editContext->Class<EquipmentComponent>("Equipment Component", "Manages equipment slots and equipping/unequipping items")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game", 0x232b318c))
                    ->DataElement(AZ::Edit::UIHandlers::Default, &EquipmentComponent::m_slotNames, "Slot Names", "List of valid equipment slot names")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &EquipmentComponent::m_equippedSlots, "Equipped Slots", "Current equipment state (read-only in editor)")
                        ->Attribute(AZ::Edit::Attributes::Visibility, AZ::Edit::PropertyVisibility::ShowChildrenOnly);
            }
        }
    }

    void EquipmentComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC("EquipmentService", 0x3c5c6e7f));
    }

    void EquipmentComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC("EquipmentService", 0x3c5c6e7f));
    }

    void EquipmentComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        required.push_back(AZ_CRC("InventoryService", 0x2a4b5c6d));
    }

    void EquipmentComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        AZ_UNUSED(dependent);
    }

    bool EquipmentComponent::EquipItem(AZ::EntityId itemId, const AZStd::string& slotName)
    {
        // Validate slot name
        bool validSlot = false;
        for (const auto& name : m_slotNames)
        {
            if (name == slotName)
            {
                validSlot = true;
                break;
            }
        }
        if (!validSlot)
        {
            return false;
        }

        // Check if slot is already occupied
        if (IsSlotOccupied(slotName))
        {
            return false;
        }

        // Check if item exists in inventory
        bool hasItem = false;
        InventoryRequestBus::EventResult(hasItem, GetEntityId(), &InventoryRequestBus::Events::ContainsItem, itemId);
        if (!hasItem)
        {
            return false;
        }

        // Remove item from inventory
        bool removed = false;
        InventoryRequestBus::EventResult(removed, GetEntityId(), &InventoryRequestBus::Events::RemoveItem, itemId);
        if (!removed)
        {
            return false;
        }

        // Equip the item
        m_equippedSlots[slotName] = itemId;

        // Notify listeners
        EquipmentNotificationBus::Event(GetEntityId(), &EquipmentNotificationBus::Events::OnItemEquipped, itemId, slotName);
        EquipmentNotificationBus::Event(GetEntityId(), &EquipmentNotificationBus::Events::OnEquipmentChanged);

        return true;
    }

    bool EquipmentComponent::UnequipItem(const AZStd::string& slotName)
    {
        // Check if slot is occupied
        if (!IsSlotOccupied(slotName))
        {
            return false;
        }

        AZ::EntityId itemId = m_equippedSlots[slotName];

        // Check if inventory has room for the item
        bool hasRoom = false;
        InventoryRequestBus::EventResult(hasRoom, GetEntityId(), &InventoryRequestBus::Events::HasRoomFor, itemId);
        if (!hasRoom)
        {
            return false;
        }

        // Add item back to inventory
        bool added = false;
        InventoryRequestBus::EventResult(added, GetEntityId(), &InventoryRequestBus::Events::AddItem, itemId);
        if (!added)
        {
            return false;
        }

        // Unequip the item
        m_equippedSlots[slotName] = AZ::EntityId();

        // Notify listeners
        EquipmentNotificationBus::Event(GetEntityId(), &EquipmentNotificationBus::Events::OnItemUnequipped, itemId, slotName);
        EquipmentNotificationBus::Event(GetEntityId(), &EquipmentNotificationBus::Events::OnEquipmentChanged);

        return true;
    }

    AZ::EntityId EquipmentComponent::GetEquippedItem(const AZStd::string& slotName) const
    {
        auto it = m_equippedSlots.find(slotName);
        if (it != m_equippedSlots.end())
        {
            return it->second;
        }
        return AZ::EntityId();
    }

    AZStd::vector<AZStd::pair<AZStd::string, AZ::EntityId>> EquipmentComponent::GetEquippedItems() const
    {
        AZStd::vector<AZStd::pair<AZStd::string, AZ::EntityId>> result;
        for (const auto& [slotName, itemId] : m_equippedSlots)
        {
            if (itemId.IsValid())
            {
                result.push_back(AZStd::make_pair(slotName, itemId));
            }
        }
        return result;
    }

    bool EquipmentComponent::IsSlotOccupied(const AZStd::string& slotName) const
    {
        auto it = m_equippedSlots.find(slotName);
        if (it != m_equippedSlots.end())
        {
            return it->second.IsValid();
        }
        return false;
    }

    AZStd::vector<AZStd::string> EquipmentComponent::GetSlotNames() const
    {
        return m_slotNames;
    }

    int EquipmentComponent::GetEquippedCount() const
    {
        int count = 0;
        for (const auto& [slotName, itemId] : m_equippedSlots)
        {
            if (itemId.IsValid())
            {
                ++count;
            }
        }
        return count;
    }
} // namespace XXProject
