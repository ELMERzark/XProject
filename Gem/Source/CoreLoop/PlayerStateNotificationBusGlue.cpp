#include "PlayerStateNotificationBusGlue.h"
#include <XXProject/PlayerStateNotificationBus.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/RTTI/BehaviorContext.h>
#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/std/string/string.h>

namespace XXProject
{
    PlayerStateNotificationBusGlue::PlayerStateNotificationBusGlue(const AZ::EntityId& entityId)
        : m_entityId(entityId)
    {
        PlayerStateNotificationBus::Handler::BusConnect(m_entityId);
    }

    PlayerStateNotificationBusGlue::~PlayerStateNotificationBusGlue()
    {
        PlayerStateNotificationBus::Handler::BusDisconnect();
    }

    void PlayerStateNotificationBusGlue::OnAttackHit(const AZ::EntityId& /*targetId*/)
    {
        AZ_Warning("PlayerStateNotificationBusGlue", false, "OnAttackHit stub called");
    }

    void PlayerStateNotificationBusGlue::OnDodgePerformed()
    {
        AZ_Warning("PlayerStateNotificationBusGlue", false, "OnDodgePerformed stub called");
    }

    void PlayerStateNotificationBusGlue::OnStaminaDepleted(const AZStd::string& /*actionAttempted*/)
    {
        AZ_Warning("PlayerStateNotificationBusGlue", false, "OnStaminaDepleted stub called");
    }

    void PlayerStateNotificationBusGlue::OnHPChanged(int /*deltaHp*/)
    {
        AZ_Warning("PlayerStateNotificationBusGlue", false, "OnHPChanged stub called");
    }

    void PlayerStateNotificationBusGlue::OnStaminaChanged(int /*deltaStamina*/)
    {
        AZ_Warning("PlayerStateNotificationBusGlue", false, "OnStaminaChanged stub called");
    }

    void PlayerStateNotificationBusGlue::OnPlayerDeath()
    {
        AZ_Warning("PlayerStateNotificationBusGlue", false, "OnPlayerDeath stub called");
    }

    void PlayerStateNotificationBusGlue::Reflect(AZ::ReflectContext* context)
    {
        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<PlayerStateNotificationBusGlue>()
                ->Version(1);
        }

        if (auto* behaviorContext = azrtti_cast<AZ::BehaviorContext*>(context))
        {
            behaviorContext->EBus<PlayerStateNotificationBus>("PlayerStateNotificationBus")
                ->Attribute(AZ::Script::Attributes::Category, "XXProject")
                ->Event("OnAttackHit", &PlayerStateNotificationBus::Events::OnAttackHit)
                ->Event("OnDodgePerformed", &PlayerStateNotificationBus::Events::OnDodgePerformed)
                ->Event("OnStaminaDepleted", &PlayerStateNotificationBus::Events::OnStaminaDepleted)
                ->Event("OnHPChanged", &PlayerStateNotificationBus::Events::OnHPChanged)
                ->Event("OnStaminaChanged", &PlayerStateNotificationBus::Events::OnStaminaChanged)
                ->Event("OnPlayerDeath", &PlayerStateNotificationBus::Events::OnPlayerDeath);
        }
    }
}
