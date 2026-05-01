#include "ItemComponent.h"

#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Component/EntityId.h>

namespace XXProject
{
    ItemComponent::ItemComponent()
    {
    }

    void ItemComponent::Init()
    {
    }

    void ItemComponent::Activate()
    {
        ItemRequestBus::Handler::BusConnect(GetEntityId());
    }

    void ItemComponent::Deactivate()
    {
        ItemRequestBus::Handler::BusDisconnect();
    }

    void ItemComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<ItemComponent, AZ::Component>()
                ->Version(1)
                ->Field("ItemName", &ItemComponent::m_itemName)
                ->Field("StackCount", &ItemComponent::m_stackCount)
                ->Field("MaxStackSize", &ItemComponent::m_maxStackSize)
                ->Field("IsStackable", &ItemComponent::m_isStackable)
                ->Field("Weight", &ItemComponent::m_weight)
                ->Field("Value", &ItemComponent::m_value)
                ->Field("ItemType", &ItemComponent::m_itemType)
                ;

            if (auto* editContext = serializeContext->GetEditContext())
            {
                editContext->Class<ItemComponent>("Item Component", "Represents an item entity with properties and use/drop logic.")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game", 0x232b318c))
                    ->DataElement(AZ::Edit::UIHandlers::Default, &ItemComponent::m_itemName, "Item Name", "Display name of the item.")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &ItemComponent::m_stackCount, "Stack Count", "Current stack count.")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &ItemComponent::m_maxStackSize, "Max Stack Size", "Maximum stack size (0 = not stackable).")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &ItemComponent::m_isStackable, "Is Stackable", "Whether the item can be stacked.")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &ItemComponent::m_weight, "Weight", "Weight of the item.")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &ItemComponent::m_value, "Value", "Value of the item (e.g., gold cost).")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &ItemComponent::m_itemType, "Item Type", "Type identifier (e.g., Weapon, Consumable, Key).")
                    ;
            }
        }
    }

    void ItemComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC_CE("ItemService"));
    }

    void ItemComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC_CE("ItemService"));
    }

    void ItemComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        AZ_UNUSED(required);
    }

    void ItemComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        AZ_UNUSED(dependent);
    }

    void ItemComponent::UseItem()
    {
        // Fire notification that the item was used.
        ItemNotificationBus::Event(GetEntityId(), &ItemNotifications::OnItemUsed);
    }

    void ItemComponent::DropItem()
    {
        // Fire notification that the item was dropped.
        ItemNotificationBus::Event(GetEntityId(), &ItemNotifications::OnItemDropped);
    }

    AZStd::string ItemComponent::GetItemName() const
    {
        return m_itemName;
    }

    int ItemComponent::GetStackCount() const
    {
        return m_stackCount;
    }

    void ItemComponent::SetStackCount(int count)
    {
        int oldCount = m_stackCount;
        m_stackCount = count;
        if (oldCount != m_stackCount)
        {
            ItemNotificationBus::Event(GetEntityId(), &ItemNotifications::OnStackCountChanged, m_stackCount, oldCount);
        }
    }

    int ItemComponent::GetMaxStackSize() const
    {
        return m_maxStackSize;
    }

    bool ItemComponent::IsStackable() const
    {
        return m_isStackable;
    }

    float ItemComponent::GetWeight() const
    {
        return m_weight;
    }

    int ItemComponent::GetValue() const
    {
        return m_value;
    }

    AZStd::string ItemComponent::GetItemType() const
    {
        return m_itemType;
    }
} // namespace XXProject
