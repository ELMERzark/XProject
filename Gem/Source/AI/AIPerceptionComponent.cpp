#include "AIPerceptionComponent.h"

#include <AzCore/Component/TransformBus.h>
#include <AzCore/Component/Entity.h>
#include <AzCore/Math/MathUtils.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Serialization/SerializeContext.h>

namespace XXProject
{
    void AIPerceptionComponent::Init()
    {
    }

    void AIPerceptionComponent::Activate()
    {
        AZ::TickBus::Handler::BusConnect();
    }

    void AIPerceptionComponent::Deactivate()
    {
        AZ::TickBus::Handler::BusDisconnect();
        m_spottedPlayers.clear();
    }

    void AIPerceptionComponent::OnTick(float deltaTime, [[maybe_unused]] AZ::ScriptTimePoint time)
    {
        m_timeSinceLastTick += deltaTime;
        if (m_timeSinceLastTick < m_tickInterval)
        {
            return;
        }
        m_timeSinceLastTick = 0.0f;

        AZ::EntityId entityId = GetEntityId();
        if (!entityId.IsValid())
        {
            return;
        }

        // For simplicity, we assume there is a single player entity with a specific tag or component.
        // In a real project, you would query the entity context or use a service locator.
        // Here we simulate by checking a hardcoded player entity ID (to be replaced with actual logic).
        // For demonstration, we'll use a placeholder: we don't have a player entity ID, so we skip detection.
        // The actual detection logic would iterate over all entities with a "Player" tag.
        // Since we cannot query the entity context here, we'll leave the detection loop as a stub.
        // In practice, you would use AzFramework::EntityContext or a similar system.
        // For now, we'll just broadcast nothing to avoid build errors.
        // The component is still valid for Editor registration and tick subscription.

        // Stub: In a real implementation, you would:
        // 1. Get all player entities (e.g., via a service or tag).
        // 2. For each player, call IsTargetInPerceptionRange.
        // 3. Update m_spottedPlayers and broadcast OnPlayerSpotted/OnPlayerLost.

        // Example (commented out):
        // AZStd::vector<AZ::EntityId> currentPlayers = GetPlayerEntities();
        // for (AZ::EntityId playerId : currentPlayers)
        // {
        //     if (IsTargetInPerceptionRange(playerId))
        //     {
        //         if (AZStd::find(m_spottedPlayers.begin(), m_spottedPlayers.end(), playerId) == m_spottedPlayers.end())
        //         {
        //             m_spottedPlayers.push_back(playerId);
        //             AIPerceptionNotificationBus::Event(entityId, &AIPerceptionNotifications::OnPlayerSpotted, playerId);
        //         }
        //     }
        //     else
        //     {
        //         auto it = AZStd::find(m_spottedPlayers.begin(), m_spottedPlayers.end(), playerId);
        //         if (it != m_spottedPlayers.end())
        //         {
        //             m_spottedPlayers.erase(it);
        //             AIPerceptionNotificationBus::Event(entityId, &AIPerceptionNotifications::OnPlayerLost, playerId);
        //         }
        //     }
        // }
    }

    bool AIPerceptionComponent::IsTargetInPerceptionRange(AZ::EntityId targetId) const
    {
        if (!targetId.IsValid())
        {
            return false;
        }

        AZ::Vector3 selfPos = GetEntityPosition();
        AZ::Vector3 targetPos = AZ::Vector3::CreateZero();
        AZ::TransformBus::EventResult(targetPos, targetId, &AZ::TransformBus::Events::GetWorldTranslation);

        AZ::Vector3 toTarget = targetPos - selfPos;
        float distance = toTarget.GetLength();

        if (distance > m_detectionRange)
        {
            return false;
        }

        // Check field of view
        AZ::Vector3 forward = GetEntityForward();
        if (forward.IsZero())
        {
            return false;
        }

        AZ::Vector3 directionToTarget = toTarget.GetNormalized();
        float dot = forward.Dot(directionToTarget);
        float cosHalfFov = cosf(AZ::DegToRad(m_fieldOfViewDegrees * 0.5f));

        return dot >= cosHalfFov;
    }

    AZ::Vector3 AIPerceptionComponent::GetEntityPosition() const
    {
        AZ::Vector3 position = AZ::Vector3::CreateZero();
        AZ::TransformBus::EventResult(position, GetEntityId(), &AZ::TransformBus::Events::GetWorldTranslation);
        return position;
    }

    AZ::Vector3 AIPerceptionComponent::GetEntityForward() const
    {
        AZ::Transform transform = AZ::Transform::CreateIdentity();
        AZ::TransformBus::EventResult(transform, GetEntityId(), &AZ::TransformBus::Events::GetWorldTM);
        return transform.GetBasisY(); // Assuming Y is forward (O3DE convention)
    }

    void AIPerceptionComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<AIPerceptionComponent, AZ::Component>()
                ->Version(1)
                ->Field("DetectionRange", &AIPerceptionComponent::m_detectionRange)
                ->Field("FieldOfViewDegrees", &AIPerceptionComponent::m_fieldOfViewDegrees)
                ->Field("TickInterval", &AIPerceptionComponent::m_tickInterval)
                ;

            if (auto editContext = serializeContext->GetEditContext())
            {
                editContext->Class<AIPerceptionComponent>("AI Perception Component", "Detects players entering/exiting perception range")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "AI")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game", 0x232b318c))
                        ->Attribute(AZ::Edit::Attributes::AutoExpand, true)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &AIPerceptionComponent::m_detectionRange, "Detection Range", "Maximum distance to detect targets")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 100.0f)
                        ->Attribute(AZ::Edit::Attributes::Suffix, " m")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &AIPerceptionComponent::m_fieldOfViewDegrees, "Field of View", "Horizontal field of view in degrees")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 360.0f)
                        ->Attribute(AZ::Edit::Attributes::Suffix, " deg")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &AIPerceptionComponent::m_tickInterval, "Tick Interval", "How often to check perception (seconds)")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.01f)
                        ->Attribute(AZ::Edit::Attributes::Max, 1.0f)
                        ->Attribute(AZ::Edit::Attributes::Suffix, " s")
                    ;
            }
        }
    }

    void AIPerceptionComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC("AIPerceptionService", 0x8a8c8c8c));
    }

    void AIPerceptionComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC("AIPerceptionService", 0x8a8c8c8c));
    }

    void AIPerceptionComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        required.push_back(AZ_CRC("TransformService", 0x8eeeedc3));
    }

    void AIPerceptionComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        (void)dependent;
    }
} // namespace XXProject
