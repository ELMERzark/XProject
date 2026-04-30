#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TickBus.h>
#include <XXProject/StaminaBus.h>

namespace XXProject
{
    class StaminaComponent
        : public AZ::Component
        , public StaminaRequestBus::Handler
        , public AZ::TickBus::Handler
    {
    public:
        AZ_COMPONENT(StaminaComponent, "{C3D4E5F6-A7B8-9012-CDEF-123456789012}");

        static void Reflect(AZ::ReflectContext* context);

        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

        StaminaComponent() = default;
        ~StaminaComponent() override = default;

        // AZ::Component
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        // StaminaRequestBus
        float GetStamina() const override;
        float GetMaxStamina() const override;
        bool SpendStamina(float amount) override;
        void RegenerateStamina(float amount) override;
        void SetStamina(float value) override;
        void SetMaxStamina(float maxStamina) override;
        bool IsStaminaDepleted() const override;
        float GetRegenRate() const override;
        void SetRegenRate(float rate) override;
        float GetRegenDelay() const override;
        void SetRegenDelay(float delay) override;

        // TickBus
        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;

    private:
        //! Current stamina value.
        float m_stamina = 100.0f;

        //! Maximum stamina value.
        float m_maxStamina = 100.0f;

        //! Stamina regeneration rate per second.
        float m_regenRate = 20.0f;

        //! Delay in seconds before regen starts after spending stamina.
        float m_regenDelay = 1.0f;

        //! Timer tracking time since last stamina spend.
        float m_timeSinceLastSpend = 0.0f;

        //! Whether stamina was fully depleted (for notification).
        bool m_wasDepleted = false;

        //! Whether stamina was fully restored (for notification).
        bool m_wasRestored = true;

        //! Notify listeners of stamina change.
        void NotifyStaminaChanged(float newStamina, float oldStamina);
    };
} // namespace XXProject
