#include "ItemPickupComponent.h"

#include <AzCore/Component/ComponentApplicationBus.h>
#include <AzCore/Component/Entity.h>
#include <AzCore/Component/TransformBus.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Serialization/SerializeContext.h>

#include <XXProject/InventoryBus.h>
#include <XXProject/ItemBus.h>

namespace XXProject
{
    void ItemPickupComponent::Init()
    {
    }

    void ItemPickupComponent::Activate()
    {
        AZ::TickBus::Handler::BusConnect();
    }

    void ItemPickupComponent::Deactivate()
    {
        AZ::TickBus::Handler::BusDisconnect();
    }

    void ItemPickupComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<ItemPickupComponent, AZ::Component>()
                ->Version(1)
                ->Field("ItemEntityId", &ItemPickupComponent::m_itemEntityId)
                ->Field("OwnerEntityId", &ItemPickupComponent::m_ownerEntityId)
                ->Field("PickupRange", &ItemPickupComponent::m_pickupRange)
                ->Field("DestroyOnPickup", &ItemPickupComponent::m_destroyOnPickup)
                ;

            if (auto* editContext = serializeContext->GetEditContext())
            {
                editContext->Class<ItemPickupComponent>("Item Pickup Component", "Enables collision-based item pickup")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject/Items")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game", 0x232b318c))
                    ->DataElement(AZ::Edit::UIHandlers::Default, &ItemPickupComponent::m_itemEntityId, "Item Entity ID", "The entity ID of the item to add to inventory")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &ItemPickupComponent::m_ownerEntityId, "Owner Entity ID", "The entity ID of the player/inventory owner")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &ItemPickupComponent::m_pickupRange, "Pickup Range", "Distance within which the item can be picked up")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.1f)
                        ->Attribute(AZ::Edit::Attributes::Max, 100.0f)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &ItemPickupComponent::m_destroyOnPickup, "Destroy On Pickup", "Whether to destroy the pickup entity after successful pickup")
                    ;
            }
        }
    }

    void ItemPickupComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC("ItemPickupService", 0x8a1b2c3d));
    }

    void ItemPickupComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC("ItemPickupService", 0x8a1b2c3d));
    }

    void ItemPickupComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        required.push_back(AZ_CRC("TransformService", 0x8ee93c3a));
    }

    void ItemPickupComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        (void)dependent;
    }

    void ItemPickupComponent::OnTick([[maybe_unused]] float deltaTime, [[maybe_unused]] AZ::ScriptTimePoint time)
    {
        if (m_pickedUp)
        {
            return;
        }

        if (!m_ownerEntityId.IsValid())
        {
            return;
        }

        // Get the position of this pickup entity
        AZ::Vector3 pickupPosition = AZ::Vector3::CreateZero();
        AZ::TransformBus::EventResult(pickupPosition, GetEntityId(), &AZ::TransformBus::Events::GetWorldTranslation);

        // Get the position of the owner entity
        AZ::Vector3 ownerPosition = AZ::Vector3::CreateZero();
        AZ::TransformBus::EventResult(ownerPosition, m_ownerEntityId, &AZ::TransformBus::Events::GetWorldTranslation);

        // Check distance
        float distance = pickupPosition.GetDistance(ownerPosition);
        if (distance <= m_pickupRange)
        {
            AttemptPickup();
        }
    }

    void ItemPickupComponent::AttemptPickup()
    {
        if (m_pickedUp)
        {
            return;
        }

        if (!m_itemEntityId.IsValid())
        {
            AZ_Warning("ItemPickupComponent", false, "ItemPickupComponent: m_itemEntityId is invalid, cannot pick up.");
            return;
        }

        if (!m_ownerEntityId.IsValid())
        {
            AZ_Warning("ItemPickupComponent", false, "ItemPickupComponent: m_ownerEntityId is invalid, cannot pick up.");
            return;
        }

        // Check if the owner's inventory has room for the item
        bool hasRoom = false;
        InventoryRequestBus::EventResult(hasRoom, m_ownerEntityId, &InventoryRequestBus::Events::HasRoomFor, m_itemEntityId);
        if (!hasRoom)
        {
            AZ_Warning("ItemPickupComponent", false, "ItemPickupComponent: Owner inventory is full, cannot pick up item.");
            // Notify that inventory is full
            InventoryNotificationBus::Event(m_ownerEntityId, &InventoryNotificationBus::Events::OnInventoryFull);
            return;
        }

        // Add the item to the owner's inventory
        bool added = false;
        InventoryRequestBus::EventResult(added, m_ownerEntityId, &InventoryRequestBus::Events::AddItem, m_itemEntityId);
        if (!added)
        {
            AZ_Warning("ItemPickupComponent", false, "ItemPickupComponent: Failed to add item to inventory.");
            return;
        }

        m_pickedUp = true;

        // Notify the item that it was picked up
        ItemNotificationBus::Event(m_itemEntityId, &ItemNotificationBus::Events::OnItemPickedUp, m_ownerEntityId);

        // Notify the inventory that an item was added
        InventoryNotificationBus::Event(m_ownerEntityId, &InventoryNotificationBus::Events::OnItemAdded, m_itemEntityId);

        // Optionally destroy the pickup entity
        if (m_destroyOnPickup)
        {
            auto* entity = GetEntity();
            if (entity)
            {
                entity->Deactivate();
                delete entity;
            }
        }
    }
} // namespace XXProject
