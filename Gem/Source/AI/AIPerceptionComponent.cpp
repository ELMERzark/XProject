#include "AIPerceptionComponent.h"

#include <AzCore/Component/Entity.h>
#include <AzCore/Component/TransformBus.h>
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

        // Notify all previously detected players as lost
        for (AZ::EntityId playerId : m_detectedPlayers)
        {
            AIPerceptionNotificationBus::Event(
                GetEntityId(),
                &AIPerceptionNotifications::OnPlayerLost,
                playerId);
            AIPerceptionNotificationBus::Event(
                GetEntityId(),
                &AIPerceptionNotifications::OnTargetLost,
                playerId);
        }
        m_detectedPlayers.clear();
    }

    void AIPerceptionComponent::OnTick(float deltaTime, [[maybe_unused]] AZ::ScriptTimePoint time)
    {
        m_accumulatedTime += deltaTime;
        if (m_accumulatedTime < m_perceptionTickInterval)
        {
            return;
        }
        m_accumulatedTime = 0.0f;

        // Check each player entity
        AZStd::vector<AZ::EntityId> currentlyDetected;
        for (AZ::EntityId playerId : m_playerEntities)
        {
            if (IsTargetInPerceptionRange(playerId))
            {
                currentlyDetected.push_back(playerId);
            }
        }

        // Detect newly spotted players
        for (AZ::EntityId playerId : currentlyDetected)
        {
            auto it = AZStd::find(m_detectedPlayers.begin(), m_detectedPlayers.end(), playerId);
            if (it == m_detectedPlayers.end())
            {
                // Newly spotted
                AIPerceptionNotificationBus::Event(
                    GetEntityId(),
                    &AIPerceptionNotifications::OnPlayerSpotted,
                    playerId);
                AIPerceptionNotificationBus::Event(
                    GetEntityId(),
                    &AIPerceptionNotifications::OnTargetDetected,
                    playerId);
            }
        }

        // Detect lost players
        for (AZ::EntityId playerId : m_detectedPlayers)
        {
            auto it = AZStd::find(currentlyDetected.begin(), currentlyDetected.end(), playerId);
            if (it == currentlyDetected.end())
            {
                // Lost sight
                AIPerceptionNotificationBus::Event(
                    GetEntityId(),
                    &AIPerceptionNotifications::OnPlayerLost,
                    playerId);
                AIPerceptionNotificationBus::Event(
                    GetEntityId(),
                    &AIPerceptionNotifications::OnTargetLost,
                    playerId);
            }
        }

        m_detectedPlayers = AZStd::move(currentlyDetected);
    }

    bool AIPerceptionComponent::IsTargetInPerceptionRange(AZ::EntityId targetId) const
    {
        if (!targetId.IsValid())
        {
            return false;
        }

        AZ::Vector3 selfPos = AZ::Vector3::CreateZero();
        AZ::TransformBus::EventResult(selfPos, GetEntityId(), &AZ::TransformBus::Events::GetWorldTranslation);

        AZ::Vector3 targetPos = AZ::Vector3::CreateZero();
        AZ::TransformBus::EventResult(targetPos, targetId, &AZ::TransformBus::Events::GetWorldTranslation);

        float distance = selfPos.GetDistance(targetPos);
        if (distance > m_detectionRange)
        {
            return false;
        }

        return IsTargetInFieldOfView(targetId);
    }

    bool AIPerceptionComponent::IsTargetInFieldOfView(AZ::EntityId targetId) const
    {
        AZ::Vector3 selfPos = AZ::Vector3::CreateZero();
        AZ::TransformBus::EventResult(selfPos, GetEntityId(), &AZ::TransformBus::Events::GetWorldTranslation);

        AZ::Vector3 targetPos = AZ::Vector3::CreateZero();
        AZ::TransformBus::EventResult(targetPos, targetId, &AZ::TransformBus::Events::GetWorldTranslation);

        AZ::Vector3 forward = AZ::Vector3::CreateAxisX(); // Default forward
        AZ::TransformBus::EventResult(forward, GetEntityId(), &AZ::TransformBus::Events::GetLocalRotationQuaternion);
        // Note: GetLocalRotationQuaternion returns a quaternion, but we need forward direction.
        // We'll use GetWorldRotation instead to get a forward vector.
        AZ::Vector3 worldForward = AZ::Vector3::CreateAxisX();
        AZ::TransformBus::EventResult(worldForward, GetEntityId(), &AZ::TransformBus::Events::GetWorldRotation);
        // GetWorldRotation returns a quaternion, but we need to extract forward.
        // Actually, GetWorldRotation returns a quaternion. We'll use GetLocalRotationQuaternion and transform.
        // Simpler: use GetWorldTM and extract forward.
        AZ::Transform worldTM = AZ::Transform::CreateIdentity();
        AZ::TransformBus::EventResult(worldTM, GetEntityId(), &AZ::TransformBus::Events::GetWorldTM);
        AZ::Vector3 forwardDir = worldTM.GetBasisX(); // X-axis is forward in O3DE

        AZ::Vector3 toTarget = targetPos - selfPos;
        toTarget.NormalizeSafe();

        float dot = forwardDir.Dot(toTarget);
        float cosHalfFov = cosf(AZ::DegToRad(m_fieldOfView * 0.5f));

        return dot >= cosHalfFov;
    }

    void AIPerceptionComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<AIPerceptionComponent, AZ::Component>()
                ->Version(1)
                ->Field("DetectionRange", &AIPerceptionComponent::m_detectionRange)
                ->Field("FieldOfView", &AIPerceptionComponent::m_fieldOfView)
                ->Field("PerceptionTickInterval", &AIPerceptionComponent::m_perceptionTickInterval)
                ->Field("PlayerEntities", &AIPerceptionComponent::m_playerEntities);

            if (AZ::EditContext* editContext = serializeContext->GetEditContext())
            {
                editContext->Class<AIPerceptionComponent>("AI Perception Component", "Detects players within range and field of view")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "AI")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game", 0x232b318c))
                        ->Attribute(AZ::Edit::Attributes::AutoExpand, true)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &AIPerceptionComponent::m_detectionRange, "Detection Range", "Maximum distance to detect players")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 100.0f)
                        ->Attribute(AZ::Edit::Attributes::Suffix, " m")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &AIPerceptionComponent::m_fieldOfView, "Field of View", "Horizontal field of view angle in degrees")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 360.0f)
                        ->Attribute(AZ::Edit::Attributes::Suffix, " deg")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &AIPerceptionComponent::m_perceptionTickInterval, "Perception Tick Interval", "Time between perception checks")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.01f)
                        ->Attribute(AZ::Edit::Attributes::Max, 5.0f)
                        ->Attribute(AZ::Edit::Attributes::Suffix, " s")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &AIPerceptionComponent::m_playerEntities, "Player Entities", "List of player entity IDs to detect");
            }
        }
    }

    void AIPerceptionComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC_CE("AIPerceptionService"));
    }

    void AIPerceptionComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC_CE("AIPerceptionService"));
    }

    void AIPerceptionComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        required.push_back(AZ_CRC_CE("TransformService"));
    }

    void AIPerceptionComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        (void)dependent;
    }
} // namespace XXProject
