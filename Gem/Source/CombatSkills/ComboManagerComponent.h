#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/std/containers/vector.h>
#include <AzCore/std/string/string.h>
#include <AzCore/Component/ComponentBus.h>
#include <AzCore/Script/ScriptTimePoint.h>
#include <AzCore/Serialization/SerializeContext.h>

namespace XXProject
{
    //! Manages combo chains for player skills.
    //! Tracks a sequence of skill activations and provides combo state information.
    class ComboManagerComponent
        : public AZ::Component
        , public AZ::TickBus::Handler
    {
    public:
        AZ_COMPONENT(ComboManagerComponent, ComboManagerComponentTypeId);

        ComboManagerComponent() = default;
        ~ComboManagerComponent() override = default;

        // AZ::Component overrides
        void Init() override {}
        void Activate() override;
        void Deactivate() override;

        // AZ::TickBus::Handler
        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;

        //! Called when a skill is activated. Updates the combo state.
        void OnSkillActivated(const AZStd::string& skillName);

        //! Returns the current combo count.
        int GetComboCount() const { return m_comboCount; }

        //! Returns true if within the combo window (can input next skill).
        bool IsInComboWindow() const;

        //! Resets the combo to zero.
        void ResetCombo();

        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void Reflect(AZ::ReflectContext* context);

    private:
        AZStd::vector<AZStd::string> m_comboSequence;  //!< Sequence of skill names in current combo
        float m_comboWindowSeconds = 1.5f;             //!< Time window for chaining next skill
        float m_timeSinceLastSkill = 0.0f;             //!< Time since last skill activation
        int m_comboCount = 0;                          //!< Current combo count

        void UpdateComboTimer(float deltaTime);
    };
} // namespace XXProject
