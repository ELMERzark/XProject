#include "Gameplay/PlayerControllerComponent.h"

#include <AzCore/Component/Entity.h>
#include <AzCore/Component/TransformBus.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Serialization/SerializeContext.h>
#include <AzFramework/Physics/CharacterBus.h>
#include <AzFramework/Physics/PhysicsSystem.h>
#include <AzFramework/Physics/Common/PhysicsSimulatedBody.h>

namespace XXProject
{
    void PlayerControllerComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<PlayerControllerComponent, AZ::Component>()
                ->Version(1)
                ->Field("MoveSpeed", &PlayerControllerComponent::m_moveSpeed);

            if (AZ::EditContext* editContext = serializeContext->GetEditContext())
            {
                editContext->Class<PlayerControllerComponent>("Player Controller", "Handles player movement via WASD input.")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject/Gameplay")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC_CE("Game"))
                    ->DataElement(AZ::Edit::UIHandlers::Default, &PlayerControllerComponent::m_moveSpeed, "Move Speed", "How fast the player moves.");
            }
        }

        PlayerControllerBus::Reflect(context);
    }

    void PlayerControllerComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC_CE("PlayerControllerService"));
    }

    void PlayerControllerComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC_CE("PlayerControllerService"));
    }

    void PlayerControllerComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        required.push_back(AZ_CRC_CE("PhysicsCharacterService"));
    }

    void PlayerControllerComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        dependent.push_back(AZ_CRC_CE("TransformService"));
    }

    void PlayerControllerComponent::Init()
    {
    }

    void PlayerControllerComponent::Activate()
    {
        AzFramework::InputChannelEventListener::Connect();
        PlayerControllerRequestBus::Handler::BusConnect(GetEntityId());
    }

    void PlayerControllerComponent::Deactivate()
    {
        PlayerControllerRequestBus::Handler::BusDisconnect();
        AzFramework::InputChannelEventListener::Disconnect();
        m_characterController = nullptr;
    }

    bool PlayerControllerComponent::OnInputChannelEventFiltered(const AzFramework::InputChannel& inputChannel)
    {
        // -- WIP: Input handling for WASD (M1) --
        // Note: This will be replaced/refined in M2 to work with the Gameplay Programmer's input mapping.
        const AzFramework::InputChannelId& channelId = inputChannel.GetInputChannelId();

        // We only process raw keyboard keys for M1 prototype.
        float x = 0.0f, y = 0.0f;
        if (channelId == AzFramework::InputDeviceKeyboard::Key::AlphanumericW)
        {
            y = 1.0f;
        }
        if (channelId == AzFramework::InputDeviceKeyboard::Key::AlphanumericS)
        {
            y = -1.0f;
        }
        if (channelId == AzFramework::InputDeviceKeyboard::Key::AlphanumericA)
        {
            x = -1.0f;
        }
        if (channelId == AzFramework::InputDeviceKeyboard::Key::AlphanumericD)
        {
            x = 1.0f;
        }

        // Normalize diagonal movement
        float len = AZStd::sqrt(x*x + y*y);
        if (len > 0.001f)
        {
            x /= len;
            y /= len;
            // Move the character via the MovementRequestBus on the PhysX Character Controller
            AzFramework::CharacterMovementRequestBus::Event(GetEntityId(), &AzFramework::CharacterMovementRequestBus::Events::AddVelocity, AZ::Vector3(x, y, 0.0f) * m_moveSpeed);
        }

        return false; // Don't consume the event, let others process it too
    }

    void PlayerControllerComponent::Move(float /*x*/, float /*y*/)
    {
        // This is called via EBus, e.g., from Lua or Editor script. For M1, we rely on direct input.
    }
} // namespace XXProject
