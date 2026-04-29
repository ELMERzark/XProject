#include "PlayerInputRequestBusGlue.h"
#include <XXProject/PlayerInputRequestBus.h>
#include <AzCore/Math/Vector2.h>
#include <AzCore/RTTI/BehaviorContext.h>
#include <AzCore/Serialization/SerializeContext.h>

namespace XXProject
{
    PlayerInputRequestBusGlue::PlayerInputRequestBusGlue()
    {
        PlayerInputRequestBus::Handler::BusConnect();
    }

    PlayerInputRequestBusGlue::~PlayerInputRequestBusGlue()
    {
        PlayerInputRequestBus::Handler::BusDisconnect();
    }

    void PlayerInputRequestBusGlue::MoveInput(const AZ::Vector2& /*input*/)
    {
        // Stub: actual implementation will be in PlayerStateComponent
        AZ_Warning("PlayerInputRequestBusGlue", false, "MoveInput stub called");
    }

    void PlayerInputRequestBusGlue::LookInput(float /*yawDelta*/, float /*pitchDelta*/)
    {
        AZ_Warning("PlayerInputRequestBusGlue", false, "LookInput stub called");
    }

    void PlayerInputRequestBusGlue::Attack()
    {
        AZ_Warning("PlayerInputRequestBusGlue", false, "Attack stub called");
    }

    void PlayerInputRequestBusGlue::Dodge()
    {
        AZ_Warning("PlayerInputRequestBusGlue", false, "Dodge stub called");
    }

    void PlayerInputRequestBusGlue::Reflect(AZ::ReflectContext* context)
    {
        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<PlayerInputRequestBusGlue>()
                ->Version(1);
        }

        if (auto* behaviorContext = azrtti_cast<AZ::BehaviorContext*>(context))
        {
            behaviorContext->EBus<PlayerInputRequestBus>("PlayerInputRequestBus")
                ->Attribute(AZ::Script::Attributes::Category, "XXProject")
                ->Event("MoveInput", &PlayerInputRequestBus::Events::MoveInput)
                ->Event("LookInput", &PlayerInputRequestBus::Events::LookInput)
                ->Event("Attack", &PlayerInputRequestBus::Events::Attack)
                ->Event("Dodge", &PlayerInputRequestBus::Events::Dodge);
        }
    }
}
