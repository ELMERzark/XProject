#include "LocomotionComponent.h"

#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Component/Entity.h>
#include <AzCore/Component/TransformBus.h>
#include <AzFramework/Input/Channels/InputChannel.h>
#include <AzFramework/Input/Devices/Keyboard/InputDeviceKeyboard.h>

namespace XXProject
{
    LocomotionComponent::LocomotionComponent()
    {
    }

    void LocomotionComponent::Init()
    {
    }

    void LocomotionComponent::Activate()
    {
        AZ::TickBus::Handler::BusConnect();
        AzFramework::InputChannelEventListener::BusConnect();
    }

    void LocomotionComponent::Deactivate()
    {
        AzFramework::InputChannelEventListener::BusDisconnect();
        AZ::TickBus::Handler::BusDisconnect();
    }

    void LocomotionComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<LocomotionComponent, AZ::Component>()
                ->Version(1)
                ->Field("WalkSpeed", &LocomotionComponent::m_walkSpeed)
                ->Field("SprintSpeed", &LocomotionComponent::m_sprintSpeed)
                ->Field("StaminaDrainPerSecond", &LocomotionComponent::m_staminaDrainPerSecond)
                ->Field("StaminaRegenDelay", &LocomotionComponent::m_staminaRegenDelay)
                ;

            if (auto editContext = serializeContext->GetEditContext())
            {
                editContext->Class<LocomotionComponent>("Locomotion Component", "Handles WASD movement, sprint, and stamina drain")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "Combat")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game", 0x232b318c))
                    ->DataElement(AZ::Edit::UIHandlers::Default, &LocomotionComponent::m_walkSpeed, "Walk Speed", "Movement speed when not sprinting")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 100.0f)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &LocomotionComponent::m_sprintSpeed, "Sprint Speed", "Movement speed when sprinting")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 100.0f)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &LocomotionComponent::m_staminaDrainPerSecond, "Stamina Drain Per Second", "Stamina consumed per second while sprinting")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 100.0f)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &LocomotionComponent::m_staminaRegenDelay, "Stamina Regen Delay", "Seconds after sprint stops before stamina regen begins")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, 10.0f)
                    ;
            }
        }
    }

    void LocomotionComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC("LocomotionService", 0x3b2c7c6a));
    }

    void LocomotionComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC("LocomotionService", 0x3b2c7c6a));
    }

    void LocomotionComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        required.push_back(AZ_CRC("StaminaService", 0x8c3b4d5e));
    }

    void LocomotionComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        dependent.push_back(AZ_CRC("TransformService", 0x8ee93c3a));
    }

    void LocomotionComponent::OnTick(float deltaTime, AZ::ScriptTimePoint time)
    {
        AZ_UNUSED(time);
        ProcessMovement(deltaTime);
        HandleSprintStamina(deltaTime);
    }

    bool LocomotionComponent::OnInputChannelEventFiltered(const AzFramework::InputChannel& inputChannel)
    {
        const AzFramework::InputDeviceId& deviceId = inputChannel.GetInputDevice().GetInputDeviceId();
        if (deviceId != AzFramework::InputDeviceKeyboard::Id)
        {
            return false;
        }

        const AzFramework::InputChannelId& channelId = inputChannel.GetInputChannelId();
        float value = inputChannel.GetValue();
        bool isActive = (value > 0.0f);

        // WASD movement
        if (channelId == AzFramework::InputDeviceKeyboard::Key::AlphanumericW)
        {
            m_moveInput.SetY(isActive ? 1.0f : 0.0f);
            m_isMoving = (m_moveInput.GetX() != 0.0f || m_moveInput.GetY() != 0.0f);
            return true;
        }
        if (channelId == AzFramework::InputDeviceKeyboard::Key::AlphanumericS)
        {
            m_moveInput.SetY(isActive ? -1.0f : 0.0f);
            m_isMoving = (m_moveInput.GetX() != 0.0f || m_moveInput.GetY() != 0.0f);
            return true;
        }
        if (channelId == AzFramework::InputDeviceKeyboard::Key::AlphanumericA)
        {
            m_moveInput.SetX(isActive ? -1.0f : 0.0f);
            m_isMoving = (m_moveInput.GetX() != 0.0f || m_moveInput.GetY() != 0.0f);
            return true;
        }
        if (channelId == AzFramework::InputDeviceKeyboard::Key::AlphanumericD)
        {
            m_moveInput.SetX(isActive ? 1.0f : 0.0f);
            m_isMoving = (m_moveInput.GetX() != 0.0f || m_moveInput.GetY() != 0.0f);
            return true;
        }

        // Sprint toggle (Left Shift)
        if (channelId == AzFramework::InputDeviceKeyboard::Key::ModifierShiftL)
        {
            if (isActive && m_isMoving)
            {
                m_isSprinting = true;
            }
            else
            {
                m_isSprinting = false;
            }
            return true;
        }

        return false;
    }

    void LocomotionComponent::ProcessMovement(float deltaTime)
    {
        if (!m_isMoving)
        {
            return;
        }

        float speed = m_isSprinting ? m_sprintSpeed : m_walkSpeed;
        AZ::Vector3 movement = m_moveInput * speed * deltaTime;

        // Apply movement to entity transform (simplified: assume no rotation).
        // ``Event`` returns void — getting a value requires ``EventResult``.
        AZ::Vector3 worldPos = AZ::Vector3::CreateZero();
        AZ::TransformBus::EventResult(worldPos, GetEntityId(), &AZ::TransformBus::Events::GetWorldTranslation);
        AZ::TransformBus::Event(GetEntityId(), &AZ::TransformBus::Events::SetWorldTranslation, worldPos + movement);
    }

    void LocomotionComponent::HandleSprintStamina(float deltaTime)
    {
        if (m_isSprinting)
        {
            m_timeSinceLastSprint = 0.0f;
            float staminaToDrain = m_staminaDrainPerSecond * deltaTime;
            StaminaRequestBus::Event(GetEntityId(), &StaminaRequestBus::Events::SpendStamina, staminaToDrain);
            m_wasSprinting = true;
        }
        else
        {
            if (m_wasSprinting)
            {
                m_timeSinceLastSprint += deltaTime;
                if (m_timeSinceLastSprint >= m_staminaRegenDelay)
                {
                    m_wasSprinting = false;
                    // Allow stamina regen to happen naturally via StaminaComponent
                }
            }
        }
    }
} // namespace XXProject
