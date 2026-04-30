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
    //! EnemyController component manages a simple state machine (Idle/Alert/Combat)
    //! for enemy AI. It listens to CombatNotificationBus for hit events and broadcasts
    //! state changes via EnemyNotificationBus.
    class EnemyController
        : public AZ::Component
        , public AZ::TickBus::Handler
        , public CombatNotificationBus::Handler
        , public EnemyRequestBus::Handler
    {
    public:
        AZ_COMPONENT(EnemyController, "{3E29ECC9-917C-47FD-AB0B-195C5D8D92FE}");

        //! Alert state enum matching the int-based EnemyRequests interface.
        enum AlertState : int
        {
            Idle = 0,
            Alert = 1,
            Combat = 2
        };

        EnemyController() = default;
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

        // CombatNotificationBus::Handler (ById, bound to this entity)
        void OnAttackPerformed(float damage) override;
        void OnBlockStarted() override;
        void OnBlockEnded() override;
        void OnHitReceived(float damage) override;
        void OnDeath() override;

        // EnemyRequestBus::Handler (ById, bound to this entity)
        void SetAlertState(int state) override;
        int GetAlertState() const override;
        void SetPatrolPath(const AZStd::vector<AZ::Vector3>& path) override;
        AZStd::vector<AZ::Vector3> GetPatrolPath() const override;
        void SetPatrolSpeed(float speed) override;
        float GetPatrolSpeed() const override;
        void SetChaseSpeed(float speed) override;
        float GetChaseSpeed() const override;
        void SetDetectionRange(float range) override;
        float GetDetectionRange() const override;
        void SetFieldOfView(float degrees) override;
        float GetFieldOfView() const override;
        void SetTargetEntity(AZ::EntityId target) override;
        AZ::EntityId GetTargetEntity() const override;
        void ClearTarget() override;
        bool IsAlive() const override;

        // Internal state machine helpers
        void TransitionToState(AlertState newState);
        void UpdateIdle(float deltaTime);
        void UpdateAlert(float deltaTime);
        void UpdateCombat(float deltaTime);

        // Configuration (exposed via Reflect)
        float m_patrolSpeed = 2.0f;
        float m_chaseSpeed = 5.0f;
        float m_detectionRange = 15.0f;
        float m_fieldOfView = 90.0f;
        float m_alertDuration = 5.0f;
        float m_combatDuration = 10.0f;

        // Runtime state
        AlertState m_currentState = Idle;
        AZStd::vector<AZ::Vector3> m_patrolPath;
        AZ::EntityId m_targetEntity;
        bool m_isAlive = true;
        float m_stateTimer = 0.0f;
        int m_patrolIndex = 0;
    };
} // namespace XXProject
