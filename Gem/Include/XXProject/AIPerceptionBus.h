#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>

namespace XXProject
{
    //! Per-entity AI perception notification interface. Listeners bind to a target
    //! EntityId and receive events when that entity's perception state changes.
    class AIPerceptionNotifications
        : public AZ::EBusTraits
    {
    public:
        // O3DE EBus convention: traits live on the *interface* (this class),
        // not on the derived bus alias — AZ::EBus<AIPerceptionNotifications> reads them
        // from AIPerceptionNotifications:: at template instantiation.
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        AZ_RTTI(AIPerceptionNotifications, "{F085AFD0-F98A-40EE-82D9-195D654CAD94}");

        virtual ~AIPerceptionNotifications() = default;

        //! Fired when the entity spots a player.
        virtual void OnPlayerSpotted(AZ::EntityId playerId) = 0;

        //! Fired when the entity loses sight of the player.
        virtual void OnPlayerLost(AZ::EntityId playerId) = 0;

        //! Fired when the entity detects any target (player or other).
        virtual void OnTargetDetected(AZ::EntityId targetId) = 0;

        //! Fired when the entity loses all targets.
        virtual void OnTargetLost(AZ::EntityId targetId) = 0;
    };

    using AIPerceptionNotificationBus = AZ::EBus<AIPerceptionNotifications>;
} // namespace XXProject
