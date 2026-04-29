#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/std/string/string.h>
#include <AzCore/Math/Vector3.h>
#include <AzCore/std/containers/vector.h>

namespace XXProject
{
    //! Spawn point descriptor returned by level query.
    struct SpawnPointInfo
    {
        AZ::EntityId    m_spawnerEntityId;  // Entity that holds this spawn point
        AZ::Vector3     m_worldPosition;    // World-space location
        AZStd::string   m_spawnTag;         "enemy_archer", "boss_arena", etc.
        int             m_priority;         Higher = preferred spawn target
    };

    //! Requests to the level system: locate spawn points by tag.
    class LevelSpawnRequests
        : public AZ::EBusTraits
    {
    public:
        // Bus configuration
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;  // Level entity or area entity

        //! Retrieve all spawn points with a given tag.
        //! @param tag       Spawn category filter ("enemy_melee", "item", etc.)
        //! @return list of matching spawn points.
        virtual AZStd::vector<SpawnPointInfo> GetSpawnPointsByTag(const AZStd::string& tag) = 0;

        //! Convenience: get exactly one preferred spawn point.
        //! @param tag       tag filter
        //! @param[out] out  filled with the highest-priority match
        //! @return true if a point was found.
        virtual bool TryGetBestSpawnPoint(const AZStd::string& tag, SpawnPointInfo& out) = 0;
    };

    using LevelSpawnRequestBus = AZ::EBus<LevelSpawnRequests>;

    //! Notifications: spawned entity lifecycle events.
    class LevelSpawnNotifications
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        //! Fired when a spawn point is registered at runtime (Editor placement, etc.)
        virtual void OnSpawnPointRegistered(const SpawnPointInfo& info) = 0;

        //! Fired when a spawn point is removed or deactivated.
        virtual void OnSpawnPointUnregistered(AZ::EntityId spawnerId) = 0;
    };

    using LevelSpawnNotificationBus = AZ::EBus<LevelSpawnNotifications>;
}
