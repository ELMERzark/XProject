#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>

namespace XXProject
{
    //! Per-entity stamina request interface. Handlers bind to their
    //! owner EntityId; callers issue ``StaminaRequestBus::Event(target, &fn, ...)``.
    class StaminaRequests
        : public AZ::EBusTraits
    {
    public:
        // O3DE EBus convention: traits live on the *interface* (this class),
        // not on a derived bus alias.
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        AZ_RTTI(StaminaRequests, "{D1E2F3A4-B5C6-4789-9012-3456789ABCDE}");

        virtual ~StaminaRequests() = default;

        //! Get current stamina value.
        virtual float GetStamina() const = 0;

        //! Get maximum stamina value.
        virtual float GetMaxStamina() const = 0;

        //! Attempt to spend stamina. Returns true on success, false if insufficient.
        virtual bool SpendStamina(float amount) = 0;

        //! Add stamina (clamped to max).
        virtual void RegenerateStamina(float amount) = 0;

        //! Set stamina to a specific value (clamped 0..max).
        virtual void SetStamina(float value) = 0;

        //! Set maximum stamina.
        virtual void SetMaxStamina(float maxStamina) = 0;

        //! Whether stamina is depleted (<= 0).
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

    using StaminaRequestBus = AZ::EBus<StaminaRequests>;

    //! Per-entity stamina notification interface.
    class StaminaNotifications
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        AZ_RTTI(StaminaNotifications, "{B2C3D4E5-F6A7-8901-BCDE-F12345678901}");

        virtual ~StaminaNotifications() = default;

        //! Called when stamina value changes.
        virtual void OnStaminaChanged(float newStamina, float oldStamina) = 0;

        //! Called when stamina is fully depleted.
        virtual void OnStaminaDepleted() = 0;

        //! Called when stamina is fully restored.
        virtual void OnStaminaRestored() = 0;

        //! Called when max stamina changes.
        virtual void OnMaxStaminaChanged(float newMaxStamina) = 0;
    };

    using StaminaNotificationBus = AZ::EBus<StaminaNotifications>;
} // namespace XXProject
