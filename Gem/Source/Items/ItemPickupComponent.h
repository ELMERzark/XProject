#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/Math/Vector3.h>
#include <AzCore/std/string/string.h>
#include <AzCore/std/containers/vector.h>

namespace AZ
{
    class ReflectContext;
}

namespace XXProject
{
    //! Component that enables an entity to be picked up by a player when they collide with it.
    //! On collision, it adds the item to the player's inventory via InventoryRequestBus.
    class ItemPickupComponent
        : public AZ::Component
        , public AZ::TickBus::Handler
    {
    public:
        AZ_COMPONENT(ItemPickupComponent, "{E7EBF306-F432-4529-9522-F71B0869C7FD}");

        ItemPickupComponent() = default;
        ~ItemPickupComponent() override = default;

        // AZ::Component overrides
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        static void Reflect(AZ::ReflectContext* context);

        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

    protected:
        // TickBus::Handler
        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;

        //! The item entity ID that this pickup represents (the item to add to inventory).
        AZ::EntityId m_itemEntityId;

        //! The entity ID of the player/inventory owner that can pick up this item.
        AZ::EntityId m_ownerEntityId;

        //! The pickup range (radius) in world units.
        float m_pickupRange = 2.0f;

        //! Whether the item has already been picked up (to prevent double-pickup).
        bool m_pickedUp = false;

        //! Whether to auto-destroy the pickup entity after successful pickup.
        bool m_destroyOnPickup = true;

    private:
        //! Perform the pickup logic: add item to owner's inventory and notify.
        void AttemptPickup();
    };
} // namespace XXProject
