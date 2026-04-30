#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/std/containers/vector.h>
#include <AzCore/Math/Vector3.h>

#include <XXProject/EnemyBus.h>
#include <XXProject/CombatBus.h>

namespace XXProject
{
    //! Enemy state machine states.
    enum class EnemyState : int
    {
        Idle = 0,
        Patrol,
        Alert,
        Combat,
        Dead
    };

    //! Component that manages enemy AI state machine, tick-driven transitions,
    //! and broadcasts state changes via EnemyNotificationBus.
    class EnemyController
        : public AZ::Component
        , public AZ::TickBus::Handler
        , public CombatNotificationBus::Handler
    {
    public:
        AZ_COMPONENT(EnemyController, "{A92F0B60-FACF-4A73-ABA2-EEEEB993F654}");

        EnemyController();
        ~EnemyController() override = default;

        // AZ::Component overrides
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        static void Reflect(AZ::ReflectContext* context);

        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

    private:
        // AZ::TickBus::Handler
        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;

        // CombatNotificationBus::Handler
        void OnAttackPerformed(float damage) override;
        void OnBlockStarted() override;
        void OnBlockEnded() override;
        void OnHitReceived(float damage) override;
        void OnDeath() override;

        // Internal state machine logic
        void TransitionToState(EnemyState newState);
        void UpdateIdle(float deltaTime);
        void UpdatePatrol(float deltaTime);
        void UpdateAlert(float deltaTime);
        void UpdateCombat(float deltaTime);
        void UpdateDead(float deltaTime);

        void BroadcastAlerted();
        void BroadcastDealerted();
        void BroadcastAttacked(float damage, AZ::EntityId attackerId);
        void BroadcastDeath();

        // Configuration (exposed via Reflect)
        float m_patrolSpeed = 2.0f;
        float m_chaseSpeed = 5.0f;
        float m_detectionRange = 15.0f;
        float m_fieldOfView = 90.0f;
        float m_alertDuration = 5.0f;
        AZStd::vector<AZ::Vector3> m_patrolPath;

        // Runtime state
        EnemyState m_currentState = EnemyState::Idle;
        float m_alertTimer = 0.0f;
        AZ::EntityId m_targetEntity;
        bool m_isAlive = true;
        int m_patrolPathIndex = 0;
        float m_patrolWaitTimer = 0.0f;
        float m_patrolWaitDuration = 2.0f;
    };
} // namespace XXProject
