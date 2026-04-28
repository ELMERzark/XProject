#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TransformBus.h>
#include <AzFramework/Input/Events/InputChannelEventListener.h>
#include <AzFramework/Physics/CharacterBus.h>
#include <AzFramework/Physics/Character.h>

#include "PlayerControllerBus.h"

namespace XXProject
{
    class PlayerControllerComponent
        : public AZ::Component
        , public AzFramework::InputChannelEventListener
        , protected PlayerControllerRequestBus::Handler
    {
    public:
        AZ_COMPONENT(PlayerControllerComponent, PlayerControllerComponentTypeId);

        static void Reflect(AZ::ReflectContext* context);
        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

        PlayerControllerComponent() = default;
        ~PlayerControllerComponent() override = default;

        // AZ::Component interface
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        // InputChannelEventListener interface
        bool OnInputChannelEventFiltered(const AzFramework::InputChannel& inputChannel) override;

        // PlayerControllerRequestBus interface
        void Move(float x, float y) override;

    private:
        //! Movement speed in meters per second.
        float m_moveSpeed = 5.0f;

        //! Pointer to the physics character controller on this entity.
        AzPhysics::Character* m_characterController = nullptr;
    };
} // namespace XXProject
