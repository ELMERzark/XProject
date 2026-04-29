#include "ComboManagerComponent.h"

#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Component/Component.h>
#include <AzCore/Component/ComponentBus.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/RTTI/BehaviorContext.h>
#include <AzCore/Script/ScriptTimePoint.h>
#include <AzCore/std/string/string.h>

namespace XXProject
{
    void ComboManagerComponent::Activate()
    {
        AZ::TickBus::Handler::BusConnect();
    }

    void ComboManagerComponent::Deactivate()
    {
        AZ::TickBus::Handler::BusDisconnect();
        ResetCombo();
    }

    void ComboManagerComponent::OnTick(float deltaTime, AZ::ScriptTimePoint /*time*/)
    {
        UpdateComboTimer(deltaTime);
    }

    void ComboManagerComponent::OnSkillActivated(const AZStd::string& skillName)
    {
        // If combo window has expired, reset before adding next
        if (!IsInComboWindow() && !m_comboSequence.empty())
        {
            ResetCombo();
        }

        m_comboSequence.push_back(skillName);
        m_comboCount++;
        m_timeSinceLastSkill = 0.0f;

        AZ_TracePrintf("ComboManagerComponent", "Combo %d: %s\n", m_comboCount, skillName.c_str());
        // TODO(next-round): Evaluate combo state, apply combo effects
    }

    bool ComboManagerComponent::IsInComboWindow() const
    {
        return m_timeSinceLastSkill <= m_comboWindowSeconds;
    }

    void ComboManagerComponent::ResetCombo()
    {
        m_comboSequence.clear();
        m_comboCount = 0;
        m_timeSinceLastSkill = 0.0f;
    }

    void ComboManagerComponent::UpdateComboTimer(float deltaTime)
    {
        if (m_comboCount > 0)
        {
            m_timeSinceLastSkill += deltaTime;
            if (m_timeSinceLastSkill > m_comboWindowSeconds)
            {
                AZ_TracePrintf("ComboManagerComponent", "Combo window expired. Resetting combo.\n");
                ResetCombo();
            }
        }
    }

    void ComboManagerComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC_CE("ComboManagerService"));
    }

    void ComboManagerComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC_CE("ComboManagerService"));
    }

    void ComboManagerComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        required.push_back(AZ_CRC_CE("SkillService")); // Requires SkillComponent for skill data
    }

    void ComboManagerComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<ComboManagerComponent, AZ::Component>()
                ->Version(1)
                ->Field("comboWindowSeconds", &ComboManagerComponent::m_comboWindowSeconds)
            ;

            if (auto* editContext = serializeContext->GetEditContext())
            {
                editContext->Class<ComboManagerComponent>("Combo Manager", "Manages skill combo chains")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Visibility, AZ::Edit::PropertyVisibility::ShowChildrenOnly)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &ComboManagerComponent::m_comboWindowSeconds, "Combo Window (s)", "Time allowed between combo inputs")
                ;
            }
        }

        if (auto* behaviorContext = azrtti_cast<AZ::BehaviorContext*>(context))
        {
            behaviorContext->EBus<ComboManagerComponent>("ComboManagerComponentBus")
                ->Event("GetComboCount", &ComboManagerComponent::GetComboCount)
                ->Event("ResetCombo", &ComboManagerComponent::ResetCombo)
                ->Event("IsInComboWindow", &ComboManagerComponent::IsInComboWindow)
            ;
        }
    }
}
