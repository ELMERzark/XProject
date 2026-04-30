#include "EnemyController.h"

#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Component/Entity.h>

namespace XXProject
{
    void EnemyController::Init()
    {
        // No initialization needed at Init time
    }

    void EnemyController::Activate()
    {
        AZ::EntityId entityId = GetEntityId();

        // Subscribe to TickBus
        AZ::TickBus::Handler::BusConnect();

        // Subscribe to CombatNotificationBus for this entity
        CombatNotificationBus::Handler::BusConnect(entityId);

        // Subscribe to EnemyRequestBus for this entity
        EnemyRequestBus::Handler::BusConnect(entityId);

        // Broadcast initial state
        EnemyNotificationBus::Event(entityId, &EnemyNotifications::OnDealerted);
    }

    void EnemyController::Deactivate()
    {
        AZ::TickBus::Handler::BusDisconnect();
        CombatNotificationBus::Handler::BusDisconnect();
        EnemyRequestBus::Handler::BusDisconnect();
    }

    void EnemyController::Reflect(AZ::ReflectContext* context)
    {
        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<EnemyController, AZ::Component>()
                ->Version(1)
                ->Field("PatrolSpeed", &EnemyController::m_patrolSpeed)
                ->Field("ChaseSpeed", &EnemyController::m_chaseSpeed)
                ->Field("DetectionRange", &EnemyController::m_detectionRange)
                ->Field("FieldOfView", &EnemyController::m_fieldOfView)
                ->Field("AlertDuration", &EnemyController::m_alertDuration)
                ->Field("CombatDuration", &EnemyController::m_combatDuration)
                ->Field("PatrolPath", &EnemyController::m_patrolPath)
                ;

            if (auto editContext = serializeContext->GetEditContext())
            {
                editContext->Class<EnemyController>("EnemyController", "Enemy AI state machine component")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "AI")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game", 0x232b318c))
                        ->Attribute(AZ::Edit::Attributes::AutoExpand, true)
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
                    ->DataElement(AZ::Edit::UIHandlers::Default, &EnemyController::m_alertDuration, "Alert Duration", "Time before returning from Alert to Idle")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 60.0f)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &EnemyController::m_combatDuration, "Combat Duration", "Time before returning from Combat to Alert")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 60.0f)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &EnemyController::m_patrolPath, "Patrol Path", "List of waypoints for patrol")
                    ;
            }
        }
    }

    void EnemyController::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC("EnemyControllerService", 0x8a1e5b3c));
    }

    void EnemyController::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC("EnemyControllerService", 0x8a1e5b3c));
    }

    void EnemyController::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        // No required services
    }

    void EnemyController::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        // No dependent services
    }

    void EnemyController::OnTick(float deltaTime, [[maybe_unused]] AZ::ScriptTimePoint time)
    {
        if (!m_isAlive)
        {
            return;
        }

        m_stateTimer += deltaTime;

        switch (m_currentState)
        {
        case Idle:
            UpdateIdle(deltaTime);
            break;
        case Alert:
            UpdateAlert(deltaTime);
            break;
        case Combat:
            UpdateCombat(deltaTime);
            break;
        default:
            break;
        }
    }

    void EnemyController::OnAttackPerformed([[maybe_unused]] float damage)
    {
        // Not used by enemy controller
    }

    void EnemyController::OnBlockStarted()
    {
        // Not used by enemy controller
    }

    void EnemyController::OnBlockEnded()
    {
        // Not used by enemy controller
    }

    void EnemyController::OnHitReceived(float damage)
    {
        if (!m_isAlive)
        {
            return;
        }

        AZ::EntityId entityId = GetEntityId();

        // Broadcast attacked event via EnemyNotificationBus
        // Note: attackerId is unknown from CombatNotificationBus, use invalid EntityId
        EnemyNotificationBus::Event(entityId, &EnemyNotifications::OnAttacked, damage, AZ::EntityId());

        // Transition to Combat state if not already there
        if (m_currentState != Combat)
        {
            TransitionToState(Combat);
        }
    }

    void EnemyController::OnDeath()
    {
        if (!m_isAlive)
        {
            return;
        }

        m_isAlive = false;
        AZ::EntityId entityId = GetEntityId();

        // Broadcast death via EnemyNotificationBus
        EnemyNotificationBus::Event(entityId, &EnemyNotifications::OnDeath);

        // Disconnect from TickBus since we're dead
        AZ::TickBus::Handler::BusDisconnect();
    }

    void EnemyController::SetAlertState(int state)
    {
        if (state >= Idle && state <= Combat)
        {
            TransitionToState(static_cast<AlertState>(state));
        }
    }

    int EnemyController::GetAlertState() const
    {
        return static_cast<int>(m_currentState);
    }

    void EnemyController::SetPatrolPath(const AZStd::vector<AZ::Vector3>& path)
    {
        m_patrolPath = path;
        m_patrolIndex = 0;
    }

    AZStd::vector<AZ::Vector3> EnemyController::GetPatrolPath() const
    {
        return m_patrolPath;
    }

    void EnemyController::SetPatrolSpeed(float speed)
    {
        m_patrolSpeed = speed;
    }

    float EnemyController::GetPatrolSpeed() const
    {
        return m_patrolSpeed;
    }

    void EnemyController::SetChaseSpeed(float speed)
    {
        m_chaseSpeed = speed;
    }

    float EnemyController::GetChaseSpeed() const
    {
        return m_chaseSpeed;
    }

    void EnemyController::SetDetectionRange(float range)
    {
        m_detectionRange = range;
    }

    float EnemyController::GetDetectionRange() const
    {
        return m_detectionRange;
    }

    void EnemyController::SetFieldOfView(float degrees)
    {
        m_fieldOfView = degrees;
    }

    float EnemyController::GetFieldOfView() const
    {
        return m_fieldOfView;
    }

    void EnemyController::SetTargetEntity(AZ::EntityId target)
    {
        m_targetEntity = target;
    }

    AZ::EntityId EnemyController::GetTargetEntity() const
    {
        return m_targetEntity;
    }

    void EnemyController::ClearTarget()
    {
        m_targetEntity.SetInvalid();
    }

    bool EnemyController::IsAlive() const
    {
        return m_isAlive;
    }

    void EnemyController::TransitionToState(AlertState newState)
    {
        if (newState == m_currentState)
        {
            return;
        }

        AlertState oldState = m_currentState;
        m_currentState = newState;
        m_stateTimer = 0.0f;

        AZ::EntityId entityId = GetEntityId();

        // Broadcast state change events
        if (newState == Combat || (newState == Alert && oldState == Idle))
        {
            EnemyNotificationBus::Event(entityId, &EnemyNotifications::OnAlerted);
        }
        else if (newState == Idle && oldState != Idle)
        {
            EnemyNotificationBus::Event(entityId, &EnemyNotifications::OnDealerted);
        }
    }

    void EnemyController::UpdateIdle([[maybe_unused]] float deltaTime)
    {
        // In Idle state, enemy patrols along the path
        if (m_patrolPath.empty())
        {
            return;
        }

        // Simple patrol logic: move to next waypoint
        // (actual movement would be handled by a separate movement component)
        // For now, just cycle through waypoints
        if (m_stateTimer >= 1.0f) // Simulate reaching waypoint every second
        {
            m_patrolIndex++;
            if (m_patrolIndex >= static_cast<int>(m_patrolPath.size()))
            {
                m_patrolIndex = 0;
                AZ::EntityId entityId = GetEntityId();
                EnemyNotificationBus::Event(entityId, &EnemyNotifications::OnPatrolPathCompleted);
            }
            m_stateTimer = 0.0f;
        }
    }

    void EnemyController::UpdateAlert(float deltaTime)
    {
        // In Alert state, enemy is suspicious but hasn't confirmed target
        // Transition back to Idle after alert duration expires
        if (m_stateTimer >= m_alertDuration)
        {
            TransitionToState(Idle);
        }
    }

    void EnemyController::UpdateCombat(float deltaTime)
    {
        // In Combat state, enemy is actively fighting
        // Transition to Alert after combat duration expires (if no new hits)
        if (m_stateTimer >= m_combatDuration)
        {
            TransitionToState(Alert);
        }
    }
} // namespace XXProject
