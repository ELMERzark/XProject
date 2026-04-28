#include "Gameplay/CombatComponent.h"

#include <AzCore/Component/Entity.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Serialization/SerializeContext.h>
#include <AzFramework/Physics/PhysicsSystem.h>
#include <AzFramework/Physics/Common/PhysicsTypes.h>
#include <AzFramework/Physics/PhysicsScene.h>
#include <AzFramework/Physics/Collision/CollisionGroups.h>

namespace XXProject
{
    void CombatComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<CombatComponent, AZ::Component>()
                ->Version(1)
                ->Field("AttackRange", &CombatComponent::m_attackRange);

            if (AZ::EditContext* editContext = serializeContext->GetEditContext())
            {
                editContext->Class<CombatComponent>("Combat", "Handles player attacks.")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject/Gameplay")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC_CE("Game"))
                    ->DataElement(AZ::Edit::UIHandlers::Default, &CombatComponent::m_attackRange, "Attack Range", "Maximum distance for an attack to connect.");
            }
        }

        CombatBus::Reflect(context);
    }

    void CombatComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC_CE("CombatService"));
    }

    void CombatComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC_CE("CombatService"));
    }

    void CombatComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        required.push_back(AZ_CRC_CE("TransformService"));
    }

    void CombatComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        dependent.push_back(AZ_CRC_CE("PhysicsCharacterService"));
    }

    void CombatComponent::Init()
    {
    }

    void CombatComponent::Activate()
    {
        CombatRequestBus::Handler::BusConnect(GetEntityId());
    }

    void CombatComponent::Deactivate()
    {
        CombatRequestBus::Handler::BusDisconnect();
    }

    void CombatComponent::Attack()
    {
        // M1 Attack: Simple raycast forward from the entity.
        AZ::Transform worldTransform = AZ::Transform::Identity();
        AZ::TransformBus::EventResult(worldTransform, GetEntityId(), &AZ::TransformBus::Events::GetWorldTM);

        AZ::Vector3 start = worldTransform.GetTranslation();
        AZ::Vector3 forward = worldTransform.GetBasisY(); // Note: O3DE default forward is Y-axis
        AZ::Vector3 end = start + forward * m_attackRange;

        AzPhysics::RayCastRequest request;
        request.m_start = start;
        request.m_direction = forward;
        request.m_distance = m_attackRange;

        // Query the default physics scene
        auto* physicsSystem = AZ::Interface<AzPhysics::SystemInterface>::Get();
        if (!physicsSystem)
        {
            return;
        }

        AzPhysics::SceneHandle sceneHandle = physicsSystem->GetDefaultSceneHandle();
        AzPhysics::RayCastResult result = physicsSystem->RayCast(sceneHandle, request);

        if (result.m_hits.size() > 0)
        {
            const AzPhysics::Hit& hit = result.m_hits[0];
            // Broadcast the hit event
            CombatNotificationBus::Broadcast(&CombatNotificationBus::Events::OnAttackHit, hit.m_hitEntityId);
        }
    }
} // namespace XXProject
