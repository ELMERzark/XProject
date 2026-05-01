#include "ItemPickupComponent.h"

#include <AzCore/Component/Entity.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Serialization/SerializeContext.h>
#include <AzFramework/Physics/PhysicsSystem.h>
#include <AzFramework/Physics/Common/PhysicsSimulatedBody.h>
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

        // Create a physics trigger body for pickup detection
        auto* physicsSystem = AZ::Interface<AzPhysics::SystemInterface>::Get();
        if (physicsSystem)
        {
            AzPhysics::ShapeColliderPairList shapeColliderPairs;
            AzPhysics::ShapeColliderPair shapeColliderPair(
                AZStd::make_shared<AzPhysics::SphereColliderConfiguration>(m_pickupRange),
                AZStd::make_shared<AzPhysics::ColliderConfiguration>()
            );
            shapeColliderPairs.emplace_back(AZStd::move(shapeColliderPair));

            AzPhysics::SimulatedBodyConfiguration bodyConfig;
            bodyConfig.m_entityId = GetEntityId();
            bodyConfig.m_debugName = "ItemPickupTrigger";
            bodyConfig.m_isTrigger = true;
            bodyConfig.m_colliderAndShapeData = shapeColliderPairs;

            m_triggerBodyHandle = physicsSystem->AddBody(AzPhysics::DefaultPhysicsSceneName, &bodyConfig);

            // Connect to collision events
            auto* sceneInterface = AZ::Interface<AzPhysics::SceneInterface>::Get();
            if (sceneInterface)
            {
                AzPhysics::SceneHandle sceneHandle = sceneInterface->GetSceneHandle(AzPhysics::DefaultPhysicsSceneName);
                m_collisionBeginHandler = AzPhysics::SystemEvents::OnCollisionBeginEvent::Handler(
                    [this](const AzPhysics::CollisionEvent& collisionEvent)
                    {
                        OnCollisionBegin(collisionEvent);
                    }
                );
                physicsSystem->RegisterOnCollisionBeginEvent(m_collisionBeginHandler);
            }
        }
    }

    void ItemPickupComponent::Deactivate()
    {
        AZ::TickBus::Handler::BusDisconnect();

        m_collisionBeginHandler.Disconnect();

        auto* physicsSystem = AZ::Interface<AzPhysics::SystemInterface>::Get();
        if (physicsSystem && m_triggerBodyHandle != AzPhysics::InvalidSimulatedBodyHandle)
        {
            physicsSystem->RemoveBody(AzPhysics::DefaultPhysicsSceneName, m_triggerBodyHandle);
            m_triggerBodyHandle = AzPhysics::InvalidSimulatedBodyHandle;
        }
    }

    void ItemPickupComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<ItemPickupComponent, AZ::Component>()
                ->Version(1)
                ->Field("ItemEntityId", &ItemPickupComponent::m_itemEntityId)
                ->Field("PickupRange", &ItemPickupComponent::m_pickupRange)
                ;

            if (auto* editContext = serializeContext->GetEditContext())
            {
                editContext->Class<ItemPickupComponent>("Item Pickup Component", "Enables an entity to be picked up by a player on collision, adding the item to the player's inventory.")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject/Items")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game", 0x232b318c))
                        ->Attribute(AZ::Edit::Attributes::AutoExpand, true)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &ItemPickupComponent::m_itemEntityId, "Item Entity", "The entity ID of the item to add to the player's inventory when picked up.")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &ItemPickupComponent::m_pickupRange, "Pickup Range", "The radius of the pickup trigger sphere.")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.1f)
                        ->Attribute(AZ::Edit::Attributes::Max, 100.0f)
                    ;
            }
        }
    }

    void ItemPickupComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC("ItemPickupService", 0x8a4c3f2b));
    }

    void ItemPickupComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC("ItemPickupService", 0x8a4c3f2b));
    }

    void ItemPickupComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        required.push_back(AZ_CRC("TransformService", 0x8ee93c57));
    }

    void ItemPickupComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        dependent.push_back(AZ_CRC("PhysicsService", 0x0a1b2c3d));
    }

    void ItemPickupComponent::OnTick([[maybe_unused]] float deltaTime, [[maybe_unused]] AZ::ScriptTimePoint time)
    {
        // Tick is used for any per-frame updates if needed (e.g., visual effects)
    }

    void ItemPickupComponent::OnCollisionBegin(const AzPhysics::CollisionEvent& collisionEvent)
    {
        if (m_collected)
        {
            return;
        }

        // Determine which entity collided with this pickup
        AZ::EntityId otherEntityId;
        if (collisionEvent.m_bodyHandle1 == m_triggerBodyHandle)
        {
            otherEntityId = collisionEvent.m_body2->GetEntityId();
        }
        else if (collisionEvent.m_bodyHandle2 == m_triggerBodyHandle)
        {
            otherEntityId = collisionEvent.m_body1->GetEntityId();
        }
        else
        {
            return;
        }

        if (!otherEntityId.IsValid())
        {
            return;
        }

        // Attempt to add the item to the colliding entity's inventory
        bool added = false;
        InventoryRequestBus::EventResult(added, otherEntityId, &InventoryRequestBus::Events::AddItem, m_itemEntityId);

        if (added)
        {
            m_collected = true;

            // Notify the item that it was picked up
            ItemNotificationBus::Event(m_itemEntityId, &ItemNotificationBus::Events::OnItemPickedUp, otherEntityId);

            // Deactivate this entity (or destroy it)
            if (GetEntity())
            {
                GetEntity()->Deactivate();
            }
        }
    }
} // namespace XXProject
