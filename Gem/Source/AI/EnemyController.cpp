#include "EnemyController.h"

#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Component/Entity.h>

namespace XXProject
{
    EnemyController::EnemyController()
    {
    }

    void EnemyController::Init()
    {
    }

    void EnemyController::Activate()
    {
        AZ::TickBus::Handler::BusConnect();
        CombatNotificationBus::Handler::BusConnect(GetEntityId());

        // Broadcast initial state
        if (m_currentState == EnemyState::Idle)
        {
            // No broadcast for idle start
        }
    }

    void EnemyController::Deactivate()
    {
        CombatNotificationBus::Handler::BusDisconnect();
        AZ::TickBus::Handler::BusDisconnect();
    }

    void EnemyController::Reflect(AZ::ReflectContext* context)
    {
        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<EnemyController, AZ::Component>()
                ->Version(1)
                ->Field("PatrolSpeed", &EnemyController::m_patrolSpeed)
                ->Field("ChaseSpeed", &EnemyController::m_chaseSpeed)
                ->Field("DetectionRange", &EnemyController::m_detectionRange)
                ->Field("FieldOfView", &EnemyController::m_fieldOfView)
                ->Field("AlertDuration", &EnemyController::m_alertDuration)
                ->Field("PatrolPath", &EnemyController::m_patrolPath)
                ;

            if (auto* editContext = serializeContext->GetEditContext())
            {
                editContext->Class<EnemyController>("EnemyController", "Enemy AI state machine component")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "AI")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game", 0x232b318c))
                    ->DataElement(AZ::Edit::UIHandlers::Default, &EnemyController::m_patrolSpeed, "Patrol Speed", "Movement speed while patrolling")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.1f)
                        ->Attribute(AZ::Edit::Attributes::Max, 20.0f)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &EnemyController::m_chaseSpeed, "Chase Speed", "Movement speed while chasing")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.1f)
                        ->Attribute(AZ::Edit::Attributes::Max, 30.0f)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &EnemyController::m_detectionRange, "Detection Range", "Range at which enemy detects targets")
                        ->Attribute(AZ::Edit::Attributes::Min, 1.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 100.0f)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &EnemyController::m_fieldOfView, "Field of View", "Field of view angle in degrees")
                        ->Attribute(AZ::Edit::Attributes::Min, 1.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 360.0f)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &EnemyController::m_alertDuration, "Alert Duration", "Time in seconds before enemy de-alerts")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 60.0f)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &EnemyController::m_patrolPath, "Patrol Path", "List of waypoints for patrol")
                    ;
            }
        }
    }

    void EnemyController::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC("EnemyControllerService", 0x8c3a3b2e));
    }

    void EnemyController::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC("EnemyControllerService", 0x8c3a3b2e));
    }

    void EnemyController::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        required.push_back(AZ_CRC("TransformService", 0x8ee93c57));
    }

    void EnemyController::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        (void)dependent;
    }

    void EnemyController::OnTick(float deltaTime, [[maybe_unused]] AZ::ScriptTimePoint time)
    {
        if (!m_isAlive)
        {
            return;
        }

        switch (m_currentState)
        {
        case EnemyState::Idle:
            UpdateIdle(deltaTime);
            break;
        case EnemyState::Patrol:
            UpdatePatrol(deltaTime);
            break;
        case EnemyState::Alert:
            UpdateAlert(deltaTime);
            break;
        case EnemyState::Combat:
            UpdateCombat(deltaTime);
            break;
        case EnemyState::Dead:
            UpdateDead(deltaTime);
            break;
        default:
            break;
        }
    }

    void EnemyController::OnAttackPerformed([[maybe_unused]] float damage)
    {
        // EnemyController does not perform attacks; ignore
    }

    void EnemyController::OnBlockStarted()
    {
        // EnemyController does not block; ignore
    }

    void EnemyController::OnBlockEnded()
    {
        // EnemyController does not block; ignore
    }

    void EnemyController::OnHitReceived(float damage)
    {
        if (!m_isAlive)
        {
            return;
        }

        // Broadcast attacked event
        BroadcastAttacked(damage, AZ::EntityId());

        // Transition to combat state if not already
        if (m_currentState != EnemyState::Combat && m_currentState != EnemyState::Dead)
        {
            TransitionToState(EnemyState::Combat);
        }
    }

    void EnemyController::OnDeath()
    {
        if (!m_isAlive)
        {
            return;
        }

        TransitionToState(EnemyState::Dead);
    }

    void EnemyController::TransitionToState(EnemyState newState)
    {
        EnemyState oldState = m_currentState;
        m_currentState = newState;

        // Handle state entry
        switch (newState)
        {
        case EnemyState::Idle:
            break;
        case EnemyState::Patrol:
            m_patrolPathIndex = 0;
            m_patrolWaitTimer = 0.0f;
            break;
        case EnemyState::Alert:
            m_alertTimer = m_alertDuration;
            BroadcastAlerted();
            break;
        case EnemyState::Combat:
            BroadcastAlerted();
            break;
        case EnemyState::Dead:
            m_isAlive = false;
            BroadcastDeath();
            break;
        default:
            break;
        }

        // Handle state exit
        if (oldState == EnemyState::Alert || oldState == EnemyState::Combat)
        {
            if (newState != EnemyState::Alert && newState != EnemyState::Combat && newState != EnemyState::Dead)
            {
                BroadcastDealerted();
            }
        }
    }

    void EnemyController::UpdateIdle([[maybe_unused]] float deltaTime)
    {
        // If we have a patrol path, start patrolling
        if (!m_patrolPath.empty())
        {
            TransitionToState(EnemyState::Patrol);
        }
    }

    void EnemyController::UpdatePatrol(float deltaTime)
    {
        if (m_patrolPath.empty())
        {
            TransitionToState(EnemyState::Idle);
            return;
        }

        // Simple patrol logic: wait at each waypoint, then move to next
        m_patrolWaitTimer += deltaTime;
        if (m_patrolWaitTimer >= m_patrolWaitDuration)
        {
            m_patrolWaitTimer = 0.0f;
            m_patrolPathIndex++;
            if (m_patrolPathIndex >= static_cast<int>(m_patrolPath.size()))
            {
                m_patrolPathIndex = 0;
                EnemyNotificationBus::Event(GetEntityId(), &EnemyNotifications::OnPatrolPathCompleted);
            }
        }
    }

    void EnemyController::UpdateAlert(float deltaTime)
    {
        m_alertTimer -= deltaTime;
        if (m_alertTimer <= 0.0f)
        {
            // De-alert: return to patrol or idle
            if (!m_patrolPath.empty())
            {
                TransitionToState(EnemyState::Patrol);
            }
            else
            {
                TransitionToState(EnemyState::Idle);
            }
        }
    }

    void EnemyController::UpdateCombat([[maybe_unused]] float deltaTime)
    {
        // Combat behavior is driven by external systems (e.g., AIPerceptionComponent)
        // This component just maintains the state and broadcasts events
    }

    void EnemyController::UpdateDead([[maybe_unused]] float deltaTime)
    {
        // No updates when dead
    }

    void EnemyController::BroadcastAlerted()
    {
        EnemyNotificationBus::Event(GetEntityId(), &EnemyNotifications::OnAlerted);
    }

    void EnemyController::BroadcastDealerted()
    {
        EnemyNotificationBus::Event(GetEntityId(), &EnemyNotifications::OnDealerted);
    }

    void EnemyController::BroadcastAttacked(float damage, AZ::EntityId attackerId)
    {
        EnemyNotificationBus::Event(GetEntityId(), &EnemyNotifications::OnAttacked, damage, attackerId);
    }

    void EnemyController::BroadcastDeath()
    {
        EnemyNotificationBus::Event(GetEntityId(), &EnemyNotifications::OnDeath);
    }
} // namespace XXProject
