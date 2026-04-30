#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/std/containers/vector.h>
#include <AzFramework/Input/Events/InputChannelEventListener.h>
#include <XXProject/CombatBus.h>
#include <XXProject/StaminaBus.h>

namespace XXProject
{
    class CombatComponent
        : public AZ::Component
        , public AzFramework::InputChannelEventListener
        , public AZ::TickBus::Handler
        , public CombatRequestBus::Handler
    {
    public:
        AZ_COMPONENT(CombatComponent, "{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}");

        CombatComponent();
        ~CombatComponent() override = default;

        // AZ::Component
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        static void Reflect(AZ::ReflectContext* context);
        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

        // InputChannelEventListener
        bool OnInputChannelEventFiltered(const AzFramework::InputChannel& inputChannel) override;

        // TickBus
        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;

        // CombatRequestBus
        void PerformAttack() override;
        void ToggleBlock() override;
        void TakeHit(float damage) override;
        bool IsBlocking() const override;
        float GetCurrentHealth() const override;
        float GetMaxHealth() const override;

    private:
        void HandleAttack();
        void HandleBlockToggle();
        void ApplyDamage(float damage);
        bool ConsumeStamina(float amount);

        // Configuration
        float m_maxHealth = 100.0f;
        float m_attackDamage = 25.0f;
        float m_attackStaminaCost = 15.0f;
        float m_blockStaminaCostPerSecond = 10.0f;
        float m_blockDamageReduction = 0.5f; // 50% damage reduction when blocking
        float m_attackCooldown = 0.5f; // seconds

        // State
        float m_currentHealth = 100.0f;
        bool m_isBlocking = false;
        float m_attackCooldownTimer = 0.0f;
        bool m_canAttack = true;
    };
} // namespace XXProject
