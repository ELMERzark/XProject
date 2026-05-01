#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/std/string/string.h>
#include <AzFramework/Physics/PhysicsSystemBus.h>
#include <AzFramework/Physics/Common/PhysicsEvents.h>
#include <AzFramework/Physics/Common/PhysicsTypes.h>

namespace XXProject
{
    //! Component that enables an entity to be picked up by a player when they collide with it.
    //! On collision, it adds the item to the player's inventory via InventoryRequestBus.
    class ItemPickupComponent
        : public AZ::Component
        , public AZ::TickBus::Handler
    {
    public:
        AZ_COMPONENT(ItemPickupComponent, "{E5F6A7B8-C9D0-4E1F-A2B3-C4D5E6F7A8B9}");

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

        //! Called when a physics collision event occurs.
        void OnCollisionBegin(const AzPhysics::CollisionEvent& collisionEvent);

        //! The item entity ID that this pickup represents (the item to add to inventory).
        AZ::EntityId m_itemEntityId;

        //! The pickup range (radius) for detection.
        float m_pickupRange = 2.0f;

        //! Whether the pickup has already been collected.
        bool m_collected = false;

        //! Handle to the physics trigger shape.
        AzPhysics::SimulatedBodyHandle m_triggerBodyHandle = AzPhysics::InvalidSimulatedBodyHandle;

        //! Connection to physics collision events.
        AzPhysics::SystemEvents::OnCollisionBeginEvent::Handler m_collisionBeginHandler;
    };
} // namespace XXProject
