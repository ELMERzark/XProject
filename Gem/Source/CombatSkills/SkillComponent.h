#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/std/containers/unordered_map.h>
#include <AzCore/std/string/string.h>
#include <AzCore/Math/Vector3.h>
#include <AzCore/Component/ComponentBus.h>
#include <AzCore/Script/ScriptTimePoint.h>
#include <AzCore/Serialization/SerializeContext.h>

namespace XXProject
{
    //! Represents the definition of a single skill/attack.
    //! Stored in SkillComponent and invoked via EBus or direct method call.
    struct SkillDefinition
    {
        AZ_TYPE_INFO(SkillDefinition, "{2A6B8E4C-9D0F-4E7A-B5C1-D3E4F5A6B7C8}");

        AZStd::string m_skillName;          //!< Display name / identifier, e.g. "LightAttack", "HeavyAttack"
        float m_staminaCost = 0.0f;         //!< Stamina consumed on activation
        float m_cooldownSeconds = 0.0f;     //!< Time before this skill can be used again
        float m_damageMultiplier = 1.0f;    //!< Multiplier against base attack power
        AZ::Vector3 m_hitBoxOffset = AZ::Vector3::CreateZero(); //!< Offset relative to player
        AZ::Vector3 m_hitBoxSize = AZ::Vector3(1.0f, 1.0f, 1.0f); //!< Dimensions of hit detection box
        bool m_isInterruptible = false;     //!< Can this skill be interrupted by damage?
        float m_animationDuration = 0.5f;   //!< Placeholder for future animation length

        static void Reflect(AZ::ReflectContext* context);
    };

    //! Manages the collection of skills available to an entity (player).
    //! Handles cooldown tracking and provides activation interface.
    class SkillComponent
        : public AZ::Component
        , public AZ::TickBus::Handler
    {
    public:
        AZ_COMPONENT(SkillComponent, SkillComponentTypeId);

        SkillComponent() = default;
        ~SkillComponent() override = default;

        // AZ::Component overrides
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        // AZ::TickBus::Handler
        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;

        //! Registers a skill definition by name.
        void RegisterSkill(const AZStd::string& skillName, const SkillDefinition& definition);

        //! Attempts to activate a skill by name.
        //! Returns true if the skill was started (stamina check passed, cooldown ready).
        bool TryActivateSkill(const AZStd::string& skillName);

        //! Returns true if the skill is not on cooldown.
        bool IsSkillReady(const AZStd::string& skillName) const;

        //! Returns the definition of a registered skill, or nullptr if not found.
        const SkillDefinition* GetSkillDefinition(const AZStd::string& skillName) const;

        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void Reflect(AZ::ReflectContext* context);

    private:
        //! Internal struct to track runtime state of a skill.
        struct SkillInstance
        {
            SkillDefinition m_definition;
            float m_currentCooldown = 0.0f;   //!< Remaining cooldown time in seconds
        };

        AZStd::unordered_map<AZStd::string, SkillInstance> m_skills; //!< Registered skills and their state

        void UpdateCooldowns(float deltaTime);
    };
} // namespace XXProject
