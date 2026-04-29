#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>

namespace XXProject
{
    //! EBus interface for querying and modifying entity stats.
    //! Designed for player and enemy entities that have StatsComponent.
    class StatsRequestBusTraits
        : public AZ::EBusTraits
    {
    public:
        //////////////////////////////////////////////////////////////////////////
        // EBusTraits overrides
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single;
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;
        //////////////////////////////////////////////////////////////////////////

        virtual ~StatsRequestBusTraits() = default;

        //! Get current health points.
        virtual float GetHealth() const = 0;

        //! Set health points directly (bypasses damage/heal logic).
        //! @param amount new health value
        virtual void SetHealth(float amount) = 0;

        //! Apply damage to entity. This reduces health by damage amount.
        //! @param damage amount of damage to apply
        virtual void ApplyDamage(float damage) = 0;

        //! Heal entity by given amount. Does not exceed MaxHealth.
        //! @param amount amount to heal
        virtual void Heal(float amount) = 0;

        //! Get maximum health.
        virtual float GetMaxHealth() const = 0;

        //! Set maximum health cap.
        virtual void SetMaxHealth(float maxHealth) = 0;

        //! Get current stamina points.
        virtual float GetStamina() const = 0;

        //! Set stamina directly.
        virtual void SetStamina(float amount) = 0;

        //! Get maximum stamina.
        virtual float GetMaxStamina() const = 0;

        //! Set maximum stamina cap.
        virtual void SetMaxStamina(float maxStamina) = 0;

        //! Consume stamina for an action. Returns true if enough stamina was available.
        //! @param cost stamina cost of the action
        //! @return true if stamina was consumed, false if insufficient stamina
        virtual bool ConsumeStamina(float cost) = 0;

        //! Check if entity has at least the given amount of stamina.
        //! @param amount stamina amount to check
        //! @return true if current stamina >= amount
        virtual bool HasEnoughStamina(float amount) const = 0;

        //! Get the attack power of this entity.
        virtual float GetAttackPower() const = 0;

        //! Set attack power.
        virtual void SetAttackPower(float power) = 0;

        //! Check if entity is dead (health <= 0).
        virtual bool IsDead() const = 0;

        //! Reset all stats to initial values.
        virtual void ResetStats() = 0;
    };

    using StatsRequestBus = AZ::EBus<StatsRequestBusTraits>;
} // namespace XXProject
