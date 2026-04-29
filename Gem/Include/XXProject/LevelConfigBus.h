#pragma once

#include <AzCore/EBus/EBus.h>

namespace XXProject
{
    //! Level-wide configuration constants.
    struct LevelConstants
    {
        float m_worldBoundaryHalf = 500.0f;    // Half-extent of playable area (meters)
        float m_safeZoneRadius = 10.0f;        // Distance around spawn point inside which no enemies spawn
        float m_deathRespawnOffset = -50.0f;    // Y offset for respawn position after fall-off
    };

    //! Global level configuration bus (singleton)
    class LevelConfigRequests
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single;
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::Single;

        //! Returns the current level constants.
        virtual const LevelConstants& GetLevelConstants() const = 0;

        //! Allows runtime tuning (e.g. from debug console or Editor).
        virtual void SetLevelConstants(const LevelConstants& newConstants) = 0;
    };

    using LevelConfigRequestBus = AZ::EBus<LevelConfigRequests>;
}
