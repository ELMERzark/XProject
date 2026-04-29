#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>

namespace XXProject
{
    //! Configuration interface for stamina regeneration behavior.
    //! Allows querying and modifying regen parameters per entity.
    class StaminaRegenConfigBusTraits
        : public AZ::EBusTraits
    {
    public:
        //////////////////////////////////////////////////////////////////////////
        // EBusTraits overrides
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single;
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;
        //////////////////////////////////////////////////////////////////////////

        virtual ~StaminaRegenConfigBusTraits() = default;

        //! Get the stamina regeneration rate per second.
        virtual float GetRegenRate() const = 0;

        //! Set the stamina regeneration rate per second.
        virtual void SetRegenRate(float rate) = 0;

        //! Get the delay after an action before regeneration resumes (in seconds).
        virtual float GetRegenDelay() const = 0;

        //! Set the delay after an action before regeneration resumes (in seconds).
        virtual void SetRegenDelay(float delaySeconds) = 0;

        //! Check if stamina regeneration is currently enabled.
        virtual bool IsRegenEnabled() const = 0;

        //! Enable/disable stamina regeneration.
        virtual void SetRegenEnabled(bool enabled) = 0;

        //! Pause regeneration for a specified duration.
        //! @param duration how long to pause regen (in seconds)
        virtual void PauseRegenForDuration(float duration) = 0;
    };

    using StaminaRegenConfigBus = AZ::EBus<StaminaRegenConfigBusTraits>;
} // namespace XXProject
