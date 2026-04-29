#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/std/string/string.h>

namespace XXProject
{
    //! Describes a trigger volume that defines an encounter boundary.
    struct EncounterTriggerConfig
    {
        AZ::EntityId m_volumeEntityId;
        AZStd::string m_encounterId;    "boss_arena_gate", "ambush_alley"
        bool m_singleActivation = true; // Whether it can fire only once.
    };

    //! Requests to configure, enable/disable encounter triggers.
    class EncounterTriggerRequests
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;  // The trigger volume entity

        //! (Re)configures the trigger with encounter metadata.
        virtual void SetTriggerConfig(const EncounterTriggerConfig& config) = 0;

        //! Enable or disable the encounter trigger manually (e.g. after activation).
        virtual void SetTriggerEnabled(bool enabled) = 0;
    };

    using EncounterTriggerRequestBus = AZ::EBus<EncounterTriggerRequests>;

    //! Notifications: encounter lifecycle events.
    class EncounterTriggerNotifications
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        //! Player entered the trigger volume; encounter begins.
        virtual void OnEncounterActivated(const AZStd::string& encounterId) = 0;

        //! Player exited the trigger volume or encounter resolved.
        virtual void OnEncounterDeactivated(const AZStd::string& encounterId) = 0;
    };

    using EncounterTriggerNotificationBus = AZ::EBus<EncounterTriggerNotifications>;
}
