#pragma once

#include <XXProject/PlayerStateNotificationBus.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/std/string/string.h>

namespace XXProject
{
    //! Glue class that both connects to the notification bus and provides default stub handlers.
    //! CombatComponent, StatsComponent, or other listeners can derive from this for default behavior.
    class PlayerStateNotificationBusGlue
        : public PlayerStateNotificationBus::Handler
    {
    public:
        PlayerStateNotificationBusGlue(const AZ::EntityId& entityId);
        ~PlayerStateNotificationBusGlue();

        // PlayerStateNotificationBus overrides (stubs)
        void OnAttackHit(const AZ::EntityId& targetId) override;
        void OnDodgePerformed() override;
        void OnStaminaDepleted(const AZStd::string& actionAttempted) override;
        void OnHPChanged(int deltaHp) override;
        void OnStaminaChanged(int deltaStamina) override;
        void OnPlayerDeath() override;

        static void Reflect(AZ::ReflectContext* context);

    private:
        AZ::EntityId m_entityId;
    };
} // namespace XXProject
