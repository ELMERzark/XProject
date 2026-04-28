#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>

namespace XXProject
{
    //! Requests for the combat system.
    class CombatRequests
    {
    public:
        AZ_RTTI(CombatRequests, "{B1A2C3D4-5E6F-7A8B-9C0D-E1F2A3B4C5D6}");
        virtual ~CombatRequests() = default;

        //! Perform an attack.
        virtual void Attack() = 0;
    };

    using CombatRequestBus = AZ::EBus<CombatRequests>;

    //! Notifications from the combat system.
    class CombatNotifications
    {
    public:
        AZ_RTTI(CombatNotifications, "{F9A8B7C6-D5E4-F3A2-B1C0-D9E8F7A6B5C4}");
        virtual ~CombatNotifications() = default;

        //! Broadcast when an attack hits an entity.
        //! @param hitEntityId The entity that was hit.
        virtual void OnAttackHit(AZ::EntityId hitEntityId) {}
    };

    using CombatNotificationBus = AZ::EBus<CombatNotifications>;
} // namespace XXProject
