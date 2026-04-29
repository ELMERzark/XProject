#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/std/string/string.h>

namespace XXProject
{
    //! EBus interface for broadcasting player state changes.
    //! PlayerStateComponent broadcasts on this bus.
    //! CombatComponent, StatsComponent, Camera, etc. can listen.
    class PlayerStateNotificationBus
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple; // Multiple listeners allowed
        using BusIdType = AZ::EntityId; // Each player entity gets its own address space

        virtual ~PlayerStateNotificationBus() = default;

        //! Broadcast when an attack hits a target.
        //! @param targetId The entity ID of the hit target.
        virtual void OnAttackHit(const AZ::EntityId& targetId) = 0;

        //! Broadcast when the player performs a dodge.
        virtual void OnDodgePerformed() = 0;

        //! Broadcast when stamina is depleted (<= 0) preventing action.
        //! @param actionAttempted The action that was blocked (e.g., "Attack" or "Dodge").
        virtual void OnStaminaDepleted(const AZStd::string& actionAttempted) = 0;

        //! Broadcast when player HP changes.
        //! @param deltaHp The change in HP (negative for damage).
        virtual void OnHPChanged(int deltaHp) = 0;

        //! Broadcast when player stamina changes.
        //! @param deltaStamina The change in stamina (negative for consumption).
        virtual void OnStaminaChanged(int deltaStamina) = 0;

        //! Broadcast when player dies (HP <= 0).
        virtual void OnPlayerDeath() = 0;
    };

    using PlayerStateNotificationBusId = AZ::EBus<PlayerStateNotificationBus>;
} // namespace XXProject
