#include "SkillComponent.h"

#include <AzCore/RTTI/BehaviorContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Component/Component.h>
#include <AzCore/Component/ComponentBus.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/Math/Vector3.h>
#include <AzCore/Script/ScriptTimePoint.h>
#include <AzCore/std/string/string.h>

namespace XXProject
{
    void SkillDefinition::Reflect(AZ::ReflectContext* context)
    {
        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<SkillDefinition>()
                ->Version(1)
                ->Field("skillName", &SkillDefinition::m_skillName)
                ->Field("staminaCost", &SkillDefinition::m_staminaCost)
                ->Field("cooldownSeconds", &SkillDefinition::m_cooldownSeconds)
                ->Field("damageMultiplier", &SkillDefinition::m_damageMultiplier)
                ->Field("hitBoxOffset", &SkillDefinition::m_hitBoxOffset)
                ->Field("hitBoxSize", &SkillDefinition::m_hitBoxSize)
                ->Field("isInterruptible", &SkillDefinition::m_isInterruptible)
                ->Field("animationDuration", &SkillDefinition::m_animationDuration)
            ;

            if (auto* editContext = serializeContext->GetEditContext())
            {
                editContext->Class<SkillDefinition>("Skill Definition", "Configuration for a single player skill")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Visibility, AZ::Edit::PropertyVisibility::ShowChildrenOnly)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &SkillDefinition::m_skillName, "Skill Name", "Identifier for this skill")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &SkillDefinition::m_staminaCost, "Stamina Cost", "Stamina consumed on activation")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &SkillDefinition::m_cooldownSeconds, "Cooldown (s)", "Seconds before skill can be used again")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &SkillDefinition::m_damageMultiplier, "Damage Multiplier", "Multiplier applied to base attack power")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &SkillDefinition::m_hitBoxOffset, "Hit Box Offset", "Offset of hit box relative to player")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &SkillDefinition::m_hitBoxSize, "Hit Box Size", "Dimensions of the hit detection box")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &SkillDefinition::m_isInterruptible, "Interruptible", "Can this skill be interrupted by damage?")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &SkillDefinition::m_animationDuration, "Animation Duration (s)", "Placeholder for future animation timeline")
                ;
            }
        }

        if (auto* behaviorContext = azrtti_cast<AZ::BehaviorContext*>(context))
        {
            behaviorContext->Class<SkillDefinition>("SkillDefinition")
                ->Attribute(AZ::Script::Attributes::Category, "Skill")
                ->Constructor()
                ->Property("skillName", BehaviorValueProperty(&SkillDefinition::m_skillName))
                ->Property("staminaCost", BehaviorValueProperty(&SkillDefinition::m_staminaCost))
                ->Property("cooldownSeconds", BehaviorValueProperty(&SkillDefinition::m_cooldownSeconds))
                ->Property("damageMultiplier", BehaviorValueProperty(&SkillDefinition::m_damageMultiplier))
            ;
        }
    }

    void SkillComponent::Init()
    {
        // Register default skills
        SkillDefinition lightAttack;
        lightAttack.m_skillName = "LightAttack";
        lightAttack.m_staminaCost = 20.0f;
        lightAttack.m_cooldownSeconds = 0.3f;
        lightAttack.m_damageMultiplier = 1.0f;
        lightAttack.m_hitBoxOffset = AZ::Vector3(1.0f, 0.0f, 0.0f);
        lightAttack.m_hitBoxSize = AZ::Vector3(1.5f, 1.0f, 1.0f);
        RegisterSkill("LightAttack", lightAttack);

        SkillDefinition heavyAttack;
        heavyAttack.m_skillName = "HeavyAttack";
        heavyAttack.m_staminaCost = 35.0f;
        heavyAttack.m_cooldownSeconds = 0.8f;
        heavyAttack.m_damageMultiplier = 2.5f;
        heavyAttack.m_hitBoxOffset = AZ::Vector3(1.5f, 0.0f, 0.0f);
        heavyAttack.m_hitBoxSize = AZ::Vector3(2.0f, 1.5f, 1.5f);
        RegisterSkill("HeavyAttack", heavyAttack);
    }

    void SkillComponent::Activate()
    {
        AZ::TickBus::Handler::BusConnect();
    }

    void SkillComponent::Deactivate()
    {
        AZ::TickBus::Handler::BusDisconnect();
        m_skills.clear();
    }

    void SkillComponent::OnTick(float deltaTime, AZ::ScriptTimePoint /*time*/)
    {
        UpdateCooldowns(deltaTime);
    }

    void SkillComponent::RegisterSkill(const AZStd::string& skillName, const SkillDefinition& definition)
    {
        SkillInstance instance;
        instance.m_definition = definition;
        instance.m_currentCooldown = 0.0f;
        m_skills[skillName] = instance;
    }

    bool SkillComponent::TryActivateSkill(const AZStd::string& skillName)
    {
        auto it = m_skills.find(skillName);
        if (it == m_skills.end())
        {
            AZ_TracePrintf("SkillComponent", "Skill '%s' not found.\n", skillName.c_str());
            return false;
        }

        SkillInstance& instance = it->second;
        if (instance.m_currentCooldown > 0.0f)
        {
            AZ_TracePrintf("SkillComponent", "Skill '%s' on cooldown (%.2f s remaining).\n", skillName.c_str(), instance.m_currentCooldown);
            return false;
        }

        // TODO(next-round): Check stamina via EBus before execution
        // if (!SoulsPlayerDataRequestBus::TryConsumeStamina(instance.m_definition.m_staminaCost)) return false;

        // Activate: set cooldown and return success
        instance.m_currentCooldown = instance.m_definition.m_cooldownSeconds;

        AZ_TracePrintf("SkillComponent", "Skill '%s' activated.\n", skillName.c_str());
        // TODO(next-round): Broadcast activation event via EBus for other systems (animation, VFX, audio)
        return true;
    }

    bool SkillComponent::IsSkillReady(const AZStd::string& skillName) const
    {
        auto it = m_skills.find(skillName);
        if (it == m_skills.end())
        {
            return false;
        }
        return it->second.m_currentCooldown <= 0.0f;
    }

    const SkillDefinition* SkillComponent::GetSkillDefinition(const AZStd::string& skillName) const
    {
        auto it = m_skills.find(skillName);
        if (it == m_skills.end())
        {
            return nullptr;
        }
        return &it->second.m_definition;
    }

    void SkillComponent::UpdateCooldowns(float deltaTime)
    {
        for (auto& pair : m_skills)
        {
            SkillInstance& instance = pair.second;
            if (instance.m_currentCooldown > 0.0f)
            {
                instance.m_currentCooldown = AZStd::max(0.0f, instance.m_currentCooldown - deltaTime);
            }
        }
    }

    void SkillComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC_CE("SkillService"));
    }

    void SkillComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC_CE("SkillService"));
    }

    void SkillComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        required.push_back(AZ_CRC_CE("StatsService"));  // Requires stats component for stamina
    }

    void SkillComponent::Reflect(AZ::ReflectContext* context)
    {
        SkillDefinition::Reflect(context);

        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<SkillComponent, AZ::Component>()
                ->Version(1)
            ;
        }

        if (auto* behaviorContext = azrtti_cast<AZ::BehaviorContext*>(context))
        {
            behaviorContext->EBus<SkillComponent>("SkillComponentBus")
                ->Event("TryActivateSkill", &SkillComponent::TryActivateSkill)
                ->Event("IsSkillReady", &SkillComponent::IsSkillReady)
            ;
        }
    }
}
