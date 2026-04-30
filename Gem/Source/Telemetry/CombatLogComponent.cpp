#include "CombatLogComponent.h"

#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Component/EntityId.h>

namespace XXProject
{
    void CombatLogComponent::Activate()
    {
        if (m_playerEntityId.IsValid())
        {
            CombatNotificationBus::Handler::BusConnect(m_playerEntityId);
            StaminaNotificationBus::Handler::BusConnect(m_playerEntityId);
        }
    }

    void CombatLogComponent::Deactivate()
    {
        CombatNotificationBus::Handler::BusDisconnect();
        StaminaNotificationBus::Handler::BusDisconnect();
    }

    void CombatLogComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<CombatLogComponent, AZ::Component>()
                ->Version(1)
                ->Field("PlayerEntityId", &CombatLogComponent::m_playerEntityId);

            if (auto* editContext = serializeContext->GetEditContext())
            {
                editContext->Class<CombatLogComponent>("CombatLogComponent", "Logs combat and stamina events to console")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game", 0x232b318c))
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &CombatLogComponent::m_playerEntityId, "Player Entity", "Entity ID of the player to listen to");
            }
        }
    }

    void CombatLogComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC_CE("CombatLogService"));
    }

    void CombatLogComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC_CE("CombatLogService"));
    }

    void CombatLogComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        AZ_UNUSED(required);
    }

    void CombatLogComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        AZ_UNUSED(dependent);
    }

    // CombatNotificationBus handlers
    void CombatLogComponent::OnAttackPerformed(float damage)
    {
        AZ_Printf("CombatLog", "OnAttackPerformed: damage=%.2f\n", damage);
    }

    void CombatLogComponent::OnBlockStarted()
    {
        AZ_Printf("CombatLog", "OnBlockStarted\n");
    }

    void CombatLogComponent::OnBlockEnded()
    {
        AZ_Printf("CombatLog", "OnBlockEnded\n");
    }

    void CombatLogComponent::OnHitReceived(float damage)
    {
        AZ_Printf("CombatLog", "OnHitReceived: damage=%.2f\n", damage);
    }

    void CombatLogComponent::OnDeath()
    {
        AZ_Printf("CombatLog", "OnDeath\n");
    }

    // StaminaNotificationBus handlers
    void CombatLogComponent::OnStaminaChanged(float newStamina, float oldStamina)
    {
        AZ_Printf("CombatLog", "OnStaminaChanged: newStamina=%.2f, oldStamina=%.2f\n", newStamina, oldStamina);
    }

    void CombatLogComponent::OnStaminaDepleted()
    {
        AZ_Printf("CombatLog", "OnStaminaDepleted\n");
    }

    void CombatLogComponent::OnStaminaRestored()
    {
        AZ_Printf("CombatLog", "OnStaminaRestored\n");
    }

    void CombatLogComponent::OnMaxStaminaChanged(float newMaxStamina)
    {
        AZ_Printf("CombatLog", "OnMaxStaminaChanged: newMaxStamina=%.2f\n", newMaxStamina);
    }
} // namespace XXProject
