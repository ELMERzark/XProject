#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/EntityId.h>
#include <XXProject/CombatBus.h>
#include <XXProject/StaminaBus.h>

namespace XXProject
{
    class CombatLogComponent
        : public AZ::Component
        , private CombatNotificationBus::Handler
        , private StaminaNotificationBus::Handler
    {
    public:
        AZ_COMPONENT(CombatLogComponent, "{A1B2C3D4-E5F6-7890-ABCD-EF1234567892}");

        CombatLogComponent() = default;
        ~CombatLogComponent() override = default;

        // AZ::Component overrides
        void Activate() override;
        void Deactivate() override;

        static void Reflect(AZ::ReflectContext* context);

        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

    private:
        // CombatNotificationBus::Handler
        void OnAttackPerformed(float damage) override;
        void OnBlockStarted() override;
        void OnBlockEnded() override;
        void OnHitReceived(float damage) override;
        void OnDeath() override;

        // StaminaNotificationBus::Handler
        void OnStaminaChanged(float newStamina, float oldStamina) override;
        void OnStaminaDepleted() override;
        void OnStaminaRestored() override;
        void OnMaxStaminaChanged(float newMaxStamina) override;

        //! The entity ID of the player to listen to.
        AZ::EntityId m_playerEntityId;
    };
} // namespace XXProject
