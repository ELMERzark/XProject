#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>

namespace XXProject
{
    //! Per-entity combat request interface. Handlers are bound to an
    //! EntityId; callers issue ``CombatRequestBus::Event(target, &fn, ...)``.
    class CombatRequests
        : public AZ::EBusTraits
    {
    public:
        // O3DE EBus convention: traits live on the *interface* (this class),
        // not on the derived bus alias — AZ::EBus<CombatRequests> reads them
        // from CombatRequests:: at template instantiation.
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        AZ_RTTI(CombatRequests, "{E1A2B3C4-D5E6-7890-ABCD-EF1234567890}");

        virtual ~CombatRequests() = default;

        //! Trigger an attack on the bound entity (uses configured stamina cost).
        virtual void PerformAttack() = 0;

        //! Flip block state on the bound entity.
        virtual void ToggleBlock() = 0;

        //! Apply incoming damage to the bound entity (block reduction handled internally).
        virtual void TakeHit(float damage) = 0;

        //! Whether the bound entity is currently blocking.
        virtual bool IsBlocking() const = 0;

        //! Current health of the bound entity.
        virtual float GetCurrentHealth() const = 0;

        //! Max health of the bound entity.
        virtual float GetMaxHealth() const = 0;
    };

    using CombatRequestBus = AZ::EBus<CombatRequests>;

    //! Per-entity combat notification interface. Listeners bind to a target
    //! EntityId and receive events as that entity's combat state changes.
    class CombatNotifications
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        AZ_RTTI(CombatNotifications, "{F2B3C4D5-E6F7-8901-ABCD-EF1234567891}");

        virtual ~CombatNotifications() = default;

        //! Fired when the entity successfully starts an attack.
        virtual void OnAttackPerformed(float damage) = 0;

        //! Fired when the entity raises its guard.
        virtual void OnBlockStarted() = 0;

        //! Fired when the entity drops its guard (manually or by stamina-out).
        virtual void OnBlockEnded() = 0;

        //! Fired when the entity takes damage (post block reduction).
        virtual void OnHitReceived(float damage) = 0;

        //! Fired once when the entity's health crosses zero.
        virtual void OnDeath() = 0;
    };

    using CombatNotificationBus = AZ::EBus<CombatNotifications>;
} // namespace XXProject
