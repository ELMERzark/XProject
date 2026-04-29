#pragma once

#include <XXProject/PlayerInputRequestBus.h>
#include <AzCore/Math/Vector2.h>
#include <AzCore/Serialization/SerializeContext.h>

namespace XXProject
{
    //! Glue class that both connects to the bus and provides a default stub handler.
    //! PlayerStateComponent can derive from this if it doesn't want to implement all bus handlers itself,
    //! or this can be a separate component that provides default reflections.
    //! This is a glue component, not the final PlayerStateComponent.
    class PlayerInputRequestBusGlue
        : public PlayerInputRequestBus::Handler
    {
    public:
        PlayerInputRequestBusGlue();
        ~PlayerInputRequestBusGlue();

        // PlayerInputRequestBus overrides (stubs)
        void MoveInput(const AZ::Vector2& input) override;
        void LookInput(float yawDelta, float pitchDelta) override;
        void Attack() override;
        void Dodge() override;

        static void Reflect(AZ::ReflectContext* context);
    };
} // namespace XXProject
