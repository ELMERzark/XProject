#pragma once

#include <AzCore/Component/Component.h>
#include <AzFramework/Input/Events/InputChannelEventListener.h>
#include <AzCore/Component/ComponentBus.h>
#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/std/containers/vector.h>
#include <AzCore/std/string/string.h>
#include <AzFramework/Input/Channels/InputChannel.h>

namespace XXProject
{
    //! Handles player input and maps it to skill activation.
    //! Listens for attack input channels and calls SkillComponent::TryActivateSkill.
    class SkillActivatorComponent
        : public AZ::Component
        , public AzFramework::InputChannelEventListener
    {
    public:
        AZ_COMPONENT(SkillActivatorComponent, SkillActivatorComponentTypeId);

        SkillActivatorComponent() = default;
        ~SkillActivatorComponent() override = default;

        // AZ::Component overrides
        void Init() override {}
        void Activate() override;
        void Deactivate() override;

        // InputChannelEventListener
        bool OnInputChannelEventFiltered(const AzFramework::InputChannel& inputChannel) override;

        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void Reflect(AZ::ReflectContext* context);

    private:
        //! Maps input channel to skill name. For example, "mouse_left" -> "LightAttack"
        struct InputToSkillMapping
        {
            AZStd::string m_inputChannelName; //!< e.g. "mouse_left", "mouse_right"
            AZStd::string m_skillName;         //!< e.g. "LightAttack", "HeavyAttack"
        };

        AZStd::vector<InputToSkillMapping> m_inputMappings;

        void LoadDefaultMappings();
    };
} // namespace XXProject
