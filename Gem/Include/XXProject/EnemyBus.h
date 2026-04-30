#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>

namespace XXProject
{
    //! Per-entity enemy AI request interface. Handlers are bound to an
    //! EntityId; callers issue ``EnemyRequestBus::Event(target, &fn, ...)``.
    class EnemyRequests
        : public AZ::EBusTraits
    {
    public:
        // O3DE EBus convention: traits live on the *interface* (this class),
        // not on the derived bus alias — AZ::EBus<EnemyRequests> reads them
        // from EnemyRequests:: at template instantiation.
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        AZ_RTTI(EnemyRequests, "{F4A8B233-7378-48CD-838D-71BCC81D62D1}");

        virtual ~EnemyRequests() = default;

        //! Set the enemy's current alert state.
        virtual void SetAlertState(int state) = 0;

        //! Get the enemy's current alert state.
        virtual int GetAlertState() const = 0;

        //! Set the enemy's patrol path (array of positions).
        virtual void SetPatrolPath(const AZStd::vector<AZ::Vector3>& path) = 0;

        //! Get the enemy's patrol path.
        virtual AZStd::vector<AZ::Vector3> GetPatrolPath() const = 0;

        //! Set the enemy's patrol speed.
        virtual void SetPatrolSpeed(float speed) = 0;

        //! Get the enemy's patrol speed.
        virtual float GetPatrolSpeed() const = 0;

        //! Set the enemy's chase speed.
        virtual void SetChaseSpeed(float speed) = 0;

        //! Get the enemy's chase speed.
        virtual float GetChaseSpeed() const = 0;

        //! Set the enemy's detection range.
        virtual void SetDetectionRange(float range) = 0;

        //! Get the enemy's detection range.
        virtual float GetDetectionRange() const = 0;

        //! Set the enemy's field of view angle (in degrees).
        virtual void SetFieldOfView(float degrees) = 0;

        //! Get the enemy's field of view angle (in degrees).
        virtual float GetFieldOfView() const = 0;

        //! Set the enemy's current target entity.
        virtual void SetTargetEntity(AZ::EntityId target) = 0;

        //! Get the enemy's current target entity.
        virtual AZ::EntityId GetTargetEntity() const = 0;

        //! Clear the enemy's current target.
        virtual void ClearTarget() = 0;

        //! Whether the enemy is currently alive.
        virtual bool IsAlive() const = 0;
    };

    using EnemyRequestBus = AZ::EBus<EnemyRequests>;

    //! Per-entity enemy notification interface. Listeners bind to a target
    //! EntityId and receive events as that enemy's state changes.
    class EnemyNotifications
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        AZ_RTTI(EnemyNotifications, "{B2C3D4E5-F6A7-8901-BCDE-F12345678902}");

        virtual ~EnemyNotifications() = default;

        //! Fired when the enemy is attacked (takes damage).
        virtual void OnAttacked(float damage, AZ::EntityId attackerId) = 0;

        //! Fired when the enemy becomes alert (enters combat state).
        virtual void OnAlerted() = 0;

        //! Fired when the enemy loses alert (returns to patrol).
        virtual void OnDealerted() = 0;

        //! Fired when the enemy dies.
        virtual void OnDeath() = 0;

        //! Fired when the enemy spots a player.
        virtual void OnPlayerSpotted(AZ::EntityId playerId) = 0;

        //! Fired when the enemy loses sight of the player.
        virtual void OnPlayerLost(AZ::EntityId playerId) = 0;

        //! Fired when the enemy's patrol path is completed.
        virtual void OnPatrolPathCompleted() = 0;
    };

    using EnemyNotificationBus = AZ::EBus<EnemyNotifications>;
} // namespace XXProject
