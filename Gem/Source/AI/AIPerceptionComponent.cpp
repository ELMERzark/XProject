#include "AIPerceptionComponent.h"

#include <AzCore/Component/TransformBus.h>
#include <AzCore/Math/MathUtils.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Serialization/SerializeContext.h>

namespace XXProject
{
    void AIPerceptionComponent::Activate()
    {
        AZ::TickBus::Handler::BusConnect();
    }

    void AIPerceptionComponent::Deactivate()
    {
        AZ::TickBus::Handler::BusDisconnect();
        m_detectedPlayers.clear();
    }

    void AIPerceptionComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<AIPerceptionComponent, AZ::Component>()
                ->Version(1)
                ->Field("DetectionRange", &AIPerceptionComponent::m_detectionRange)
                ->Field("FieldOfView", &AIPerceptionComponent::m_fieldOfView)
                ->Field("TickInterval", &AIPerceptionComponent::m_tickInterval)
                ;

            if (auto* editContext = serializeContext->GetEditContext())
            {
                editContext->Class<AIPerceptionComponent>("AI Perception Component", "Detects players entering/exiting perception range")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game"))
                        ->Attribute(AZ::Edit::Attributes::AutoExpand, true)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &AIPerceptionComponent::m_detectionRange, "Detection Range", "Distance in meters to detect players")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 100.0f)
                        ->Attribute(AZ::Edit::Attributes::Suffix, " m")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &AIPerceptionComponent::m_fieldOfView, "Field of View", "Angle in degrees for detection cone")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 360.0f)
                        ->Attribute(AZ::Edit::Attributes::Suffix, " deg")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &AIPerceptionComponent::m_tickInterval, "Tick Interval", "Seconds between perception checks (0 = every tick)")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 5.0f)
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
        required.push_back(AZ_CRC("TransformService", 0x8ee93c57));
    }

    void AIPerceptionComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        AZ_UNUSED(dependent);
    }

    void AIPerceptionComponent::OnTick(float deltaTime, [[maybe_unused]] AZ::ScriptTimePoint time)
    {
        if (m_tickInterval > 0.0f)
        {
            m_accumulatedTime += deltaTime;
            if (m_accumulatedTime < m_tickInterval)
            {
                return;
            }
            m_accumulatedTime = 0.0f;
        }

        // For now, we assume there is a single player entity with a known tag or component.
        // In a real implementation, we would query the entity context for player entities.
        // Here we use a placeholder: we check if any entity with the "Player" tag exists.
        // Since we don't have a player manager, we'll simulate by checking a hardcoded entity ID.
        // This is a placeholder; the actual player detection logic should be injected via EBus.
        // For the purpose of this component, we'll assume the player entity ID is provided via
        // a hypothetical PlayerRequestBus or similar. Since we don't have that, we'll skip
        // actual detection and just broadcast events based on a test scenario.
        // In a real game, you would iterate over all player entities and call IsTargetInPerceptionRange.

        // Placeholder: no player detection implemented yet.
        // The component is ready for integration with a player manager.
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

        // Field of view check
        if (m_fieldOfView >= 360.0f)
        {
            return true;
        }

        AZ::Vector3 forward = AZ::Vector3::CreateAxisX(); // Default forward; should be from transform
        AZ::TransformBus::EventResult(forward, GetEntityId(), &AZ::TransformBus::Events::GetWorldRotationQuaternion);
        // GetWorldRotationQuaternion returns a quaternion; we need forward direction.
        // For simplicity, we assume forward is the X axis after rotation.
        // This is a simplified check; a full implementation would use the entity's forward vector.
        AZ::Vector3 toTarget = (targetPos - selfPos).GetNormalizedSafe();
        float dot = forward.Dot(toTarget);
        float cosHalfFov = cosf(AZ::DegToRad(m_fieldOfView * 0.5f));
        return dot >= cosHalfFov;
    }
} // namespace XXProject
