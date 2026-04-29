#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Math/Vector2.h>

namespace XXProject
{
    //! EBus interface for sending player input events to the player state machine.
    //! PlayerControllerComponent will broadcast on this bus.
    //! PlayerStateComponent will listen on this bus and respond to inputs.
    class PlayerInputRequestBus
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::Single;
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single; // Only one listener (the player state machine)

        virtual ~PlayerInputRequestBus() = default;

        //! Called each frame with the movement input from WASD.
        //! @param input The normalized 2D vector where X=A/D axis, Y=W/S axis.
        virtual void MoveInput(const AZ::Vector2& input) = 0;

        //! Called each frame with the look input from mouse.
        //! @param yawDelta The horizontal mouse delta.
        //! @param pitchDelta The vertical mouse delta.
        virtual void LookInput(float yawDelta, float pitchDelta) = 0;

        //! Called when the player presses the attack button (left mouse click, momentary).
        virtual void Attack() = 0;

        //! Called when the player presses the dodge button (spacebar, momentary).
        virtual void Dodge() = 0;
    };

    using PlayerInputRequestBusId = AZ::EBus<PlayerInputRequestBus>;
} // namespace XXProject
