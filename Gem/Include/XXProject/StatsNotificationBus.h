#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>

namespace XXProject
{
    //! Events broadcast when entity stats change.
    //! Handlers can react to health changes, stamina changes, or death.
    class StatsNotificationBusTraits
        : public AZ::EBusTraits
    {
    public:
        //////////////////////////////////////////////////////////////////////////
        // EBusTraits overrides
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;
        //////////////////////////////////////////////////////////////////////////

        virtual ~StatsNotificationBusTraits() = default;

        //! Called when health changes.
        //! @param oldHealth health value before change
        //! @param newHealth health value after change
        virtual void OnHealthChanged(float oldHealth, float newHealth) = 0;

        //! Called when stamina changes.
        //! @param oldStamina stamina value before change
        //! @param newStamina stamina value after change
        virtual void OnStaminaChanged(float oldStamina, float newStamina) = 0;

        //! Called when entity dies (health reaches <= 0).
        virtual void OnDeath() = 0;

        //! Called when entity is healed.
        //! @param healAmount amount healed
        virtual void OnHealed(float healAmount) = 0;

        //! Called when entity takes damage.
        //! @param damageAmount amount of damage taken
        //! @param attackerId entity ID of the attacker
        virtual void OnDamaged(float damageAmount, AZ::EntityId attackerId) = 0;

        //! Called when entity's max health changes.
        //! @param oldMax previous max health
        //! @param newMax new max health
        virtual void OnMaxHealthChanged(float oldMax, float newMax) = 0;

        //! Called when entity's max stamina changes.
        //! @param oldMax previous max stamina
        //! @param newMax new max stamina
        virtual void OnMaxStaminaChanged(float oldMax, float newMax) = 0;
    };

    using StatsNotificationBus = AZ::EBus<StatsNotificationBusTraits>;
} // namespace XXProject
