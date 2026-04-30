#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>

namespace XXProject
{
    //! Interface for stamina-related operations.
    class StaminaRequests
    {
    public:
        AZ_RTTI(StaminaRequests, "{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}");

        //! Get current stamina value.
        virtual float GetStamina() const = 0;

        //! Get maximum stamina value.
        virtual float GetMaxStamina() const = 0;

        //! Attempt to spend stamina. Returns true if successful.
        virtual bool SpendStamina(float amount) = 0;

        //! Regenerate stamina by a given amount (clamped to max).
        virtual void RegenerateStamina(float amount) = 0;

        //! Set stamina to a specific value (clamped 0..max).
        virtual void SetStamina(float value) = 0;

        //! Set maximum stamina.
        virtual void SetMaxStamina(float maxStamina) = 0;

        //! Check if stamina is depleted (<= 0).
        virtual bool IsStaminaDepleted() const = 0;

        //! Get the current regen rate per second.
        virtual float GetRegenRate() const = 0;

        //! Set the regen rate per second.
        virtual void SetRegenRate(float rate) = 0;

        //! Get the delay before regen starts after spending.
        virtual float GetRegenDelay() const = 0;

        //! Set the delay before regen starts after spending.
        virtual void SetRegenDelay(float delay) = 0;
    };

    //! EBus for stamina requests.
    using StaminaRequestBus = AZ::EBus<StaminaRequests>;

    //! Notifications for stamina changes.
    class StaminaNotifications
    {
    public:
        AZ_RTTI(StaminaNotifications, "{B2C3D4E5-F6A7-8901-BCDE-F12345678901}");

        //! Called when stamina value changes.
        virtual void OnStaminaChanged(float newStamina, float oldStamina) = 0;

        //! Called when stamina is fully depleted.
        virtual void OnStaminaDepleted() = 0;

        //! Called when stamina is fully restored.
        virtual void OnStaminaRestored() = 0;

        //! Called when max stamina changes.
        virtual void OnMaxStaminaChanged(float newMaxStamina) = 0;
    };

    //! EBus for stamina notifications.
    using StaminaNotificationBus = AZ::EBus<StaminaNotifications>;
} // namespace XXProject
