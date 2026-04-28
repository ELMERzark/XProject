#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Math/Vector3.h>

namespace XXProject
{
    //! Requests for controlling the player character.
    class PlayerControllerRequests
    {
    public:
        AZ_RTTI(PlayerControllerRequests, "{E4F5A6C7-8B9D-4A1E-8F2C-3D4E5F6A7B8C}");
        virtual ~PlayerControllerRequests() = default;

        //! Sets the movement direction.
        //! @param x Normalized horizontal input (-1 to 1).
        //! @param y Normalized vertical input (-1 to 1).
        virtual void Move(float x, float y) = 0;
    };

    //! EBus for sending requests to the player controller.
    using PlayerControllerRequestBus = AZ::EBus<PlayerControllerRequests>;

    //! Notifications from the player controller.
    class PlayerControllerNotifications
    {
    public:
        AZ_RTTI(PlayerControllerNotifications, "{9A8B7C6D-5E4F-3A2B-1C0D-E9F8A7B6C5D4}");
        virtual ~PlayerControllerNotifications() = default;

        //! Broadcast when the player's position changes significantly.
        //! @param newPosition The new world position of the player.
        virtual void OnPlayerMoved(const AZ::Vector3& newPosition) {}
    };

    using PlayerControllerNotificationBus = AZ::EBus<PlayerControllerNotifications>;
} // namespace XXProject
