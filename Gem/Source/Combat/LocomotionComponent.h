#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/Math/Vector3.h>
#include <AzFramework/Input/Events/InputChannelEventListener.h>
#include <XXProject/StaminaBus.h>

namespace XXProject
{
    class LocomotionComponent
        : public AZ::Component
        , public AZ::TickBus::Handler
        , public AzFramework::InputChannelEventListener
    {
    public:
        AZ_COMPONENT(LocomotionComponent, "{A1B2C3D6-E5F6-4789-9012-3456789AB002}");

        LocomotionComponent();
        ~LocomotionComponent() override = default;

        // AZ::Component
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        static void Reflect(AZ::ReflectContext* context);
        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

    private:
        // AZ::TickBus
        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;

        // AzFramework::InputChannelEventListener
        bool OnInputChannelEventFiltered(const AzFramework::InputChannel& inputChannel) override;

        // Movement state
        AZ::Vector3 m_moveInput = AZ::Vector3::CreateZero();
        bool m_isSprinting = false;
        bool m_isMoving = false;

        // Configurable properties
        float m_walkSpeed = 5.0f;
        float m_sprintSpeed = 10.0f;
        float m_staminaDrainPerSecond = 15.0f;
        float m_staminaRegenDelay = 1.0f; // seconds after sprint stops before regen

        // Internal
        float m_timeSinceLastSprint = 0.0f;
        bool m_wasSprinting = false;

        void ProcessMovement(float deltaTime);
        void HandleSprintStamina(float deltaTime);
    };
} // namespace XXProject
