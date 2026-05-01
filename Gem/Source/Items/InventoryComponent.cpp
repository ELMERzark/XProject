#include "InventoryComponent.h"

#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Component/Entity.h>
#include <XXProject/ItemBus.h>

namespace XXProject
{
    void InventoryComponent::Init()
    {
        // No initialization needed at Init time
    }

    void InventoryComponent::Activate()
    {
        InventoryRequestBus::Handler::BusConnect(GetEntityId());
    }

    void InventoryComponent::Deactivate()
    {
        InventoryRequestBus::Handler::BusDisconnect();
    }

    void InventoryComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<InventoryComponent, AZ::Component>()
                ->Version(1)
                ->Field("m_items", &InventoryComponent::m_items)
                ->Field("m_capacity", &InventoryComponent::m_capacity);

            if (auto* editContext = serializeContext->GetEditContext())
            {
                editContext->Class<InventoryComponent>("Inventory Component", "Manages a collection of items")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game", 0x232b318c))
                    ->DataElement(AZ::Edit::UIHandlers::Default, &InventoryComponent::m_capacity, "Capacity", "Maximum number of slots (0 = unlimited)")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &InventoryComponent::m_items, "Items", "List of item entity IDs");
            }
        }
    }

    void InventoryComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC("InventoryService", 0x2b8b1c3a));
    }

    void InventoryComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC("InventoryService", 0x2b8b1c3a));
    }

    void InventoryComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        // No required services
        AZ_UNUSED(required);
    }

    void InventoryComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        // No dependent services
        AZ_UNUSED(dependent);
    }

    bool InventoryComponent::AddItem(AZ::EntityId itemId)
    {
        if (!itemId.IsValid())
        {
            return false;
        }

        // Check capacity (0 means unlimited)
        if (m_capacity > 0 && static_cast<int>(m_items.size()) >= m_capacity)
        {
            // Fire inventory full notification if not already full
            if (!m_wasFull)
            {
                m_wasFull = true;
                InventoryNotificationBus::Event(GetEntityId(), &InventoryNotifications::OnInventoryFull);
            }
            return false;
        }

        // Check if item already exists (prevent duplicates)
        for (const auto& existingId : m_items)
        {
            if (existingId == itemId)
            {
                return false;
            }
        }

        m_items.push_back(itemId);

        // Notify that item was added
        InventoryNotificationBus::Event(GetEntityId(), &InventoryNotifications::OnItemAdded, itemId);

        // Notify item that it was picked up
        ItemNotificationBus::Event(itemId, &ItemNotifications::OnItemPickedUp, GetEntityId());

        // If inventory was full and now has room, fire no-longer-full notification
        if (m_wasFull && static_cast<int>(m_items.size()) < m_capacity)
        {
            m_wasFull = false;
            InventoryNotificationBus::Event(GetEntityId(), &InventoryNotifications::OnInventoryNoLongerFull);
        }

        return true;
    }

    bool InventoryComponent::RemoveItem(AZ::EntityId itemId)
    {
        if (!itemId.IsValid())
        {
            return false;
        }

        auto it = AZStd::find(m_items.begin(), m_items.end(), itemId);
        if (it == m_items.end())
        {
            return false;
        }

        m_items.erase(it);

        // Notify that item was removed
        InventoryNotificationBus::Event(GetEntityId(), &InventoryNotifications::OnItemRemoved, itemId);

        // If inventory was full and now has room, fire no-longer-full notification
        if (m_wasFull && static_cast<int>(m_items.size()) < m_capacity)
        {
            m_wasFull = false;
            InventoryNotificationBus::Event(GetEntityId(), &InventoryNotifications::OnInventoryNoLongerFull);
        }

        return true;
    }

    int InventoryComponent::GetItemCount([[maybe_unused]] AZ::EntityId itemId) const
    {
        int count = 0;
        for (const auto& existingId : m_items)
        {
            if (existingId == itemId)
            {
                ++count;
            }
        }
        return count;
    }

    int InventoryComponent::GetOccupiedSlots() const
    {
        return static_cast<int>(m_items.size());
    }

    int InventoryComponent::GetCapacity() const
    {
        return m_capacity;
    }

    void InventoryComponent::SetCapacity(int capacity)
    {
        int oldCapacity = m_capacity;
        m_capacity = capacity;

        // If capacity decreased below current item count, remove excess items
        if (m_capacity > 0 && static_cast<int>(m_items.size()) > m_capacity)
        {
            // Remove items from the end until we fit
            while (static_cast<int>(m_items.size()) > m_capacity)
            {
                AZ::EntityId removedId = m_items.back();
                m_items.pop_back();
                InventoryNotificationBus::Event(GetEntityId(), &InventoryNotifications::OnItemRemoved, removedId);
            }
        }

        InventoryNotificationBus::Event(GetEntityId(), &InventoryNotifications::OnCapacityChanged, m_capacity, oldCapacity);

        // Update full state
        bool isFull = (m_capacity > 0 && static_cast<int>(m_items.size()) >= m_capacity);
        if (isFull && !m_wasFull)
        {
            m_wasFull = true;
            InventoryNotificationBus::Event(GetEntityId(), &InventoryNotifications::OnInventoryFull);
        }
        else if (!isFull && m_wasFull)
        {
            m_wasFull = false;
            InventoryNotificationBus::Event(GetEntityId(), &InventoryNotifications::OnInventoryNoLongerFull);
        }
    }

    bool InventoryComponent::HasRoomFor([[maybe_unused]] AZ::EntityId itemId) const
    {
        if (m_capacity == 0)
        {
            return true;
        }
        return static_cast<int>(m_items.size()) < m_capacity;
    }

    bool InventoryComponent::ContainsItem(AZ::EntityId itemId) const
    {
        for (const auto& existingId : m_items)
        {
            if (existingId == itemId)
            {
                return true;
            }
        }
        return false;
    }

    AZStd::vector<AZ::EntityId> InventoryComponent::GetAllItems() const
    {
        return m_items;
    }
} // namespace XXProject
