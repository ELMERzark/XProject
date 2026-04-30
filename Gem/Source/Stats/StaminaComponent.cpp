#include "StaminaComponent.h"

#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Component/Entity.h>

namespace XXProject
{
    void StaminaComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<StaminaComponent, AZ::Component>()
                ->Version(1)
                ->Field("Stamina", &StaminaComponent::m_stamina)
                ->Field("MaxStamina", &StaminaComponent::m_maxStamina)
                ->Field("RegenRate", &StaminaComponent::m_regenRate)
                ->Field("RegenDelay", &StaminaComponent::m_regenDelay)
                ;

            if (auto editContext = serializeContext->GetEditContext())
            {
                editContext->Class<StaminaComponent>("Stamina Component", "Manages stamina pool with regeneration")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game", 0x232b318c))
                        ->Attribute(AZ::Edit::Attributes::AutoExpand, true)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &StaminaComponent::m_stamina, "Stamina", "Current stamina value")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Max, &StaminaComponent::m_maxStamina)
                        ->Attribute(AZ::Edit::Attributes::Suffix, " points")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &StaminaComponent::m_maxStamina, "Max Stamina", "Maximum stamina capacity")
                        ->Attribute(AZ::Edit::Attributes::Min, 1.0f)
                        ->Attribute(AZ::Edit::Attributes::Suffix, " points")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &StaminaComponent::m_regenRate, "Regen Rate", "Stamina regenerated per second")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Suffix, " pts/s")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &StaminaComponent::m_regenDelay, "Regen Delay", "Delay in seconds before regen starts after spending")
                        ->Attribute(AZ::Edit::Attributes::Min, 0.0f)
                        ->Attribute(AZ::Edit::Attributes::Suffix, " s")
                    ;
            }
        }
    }

    void StaminaComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC("StaminaService", 0x8c3c3b3a));
    }

    void StaminaComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC("StaminaService", 0x8c3c3b3a));
    }

    void StaminaComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        // No required services
        (void)required;
    }

    void StaminaComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        // No dependent services
        (void)dependent;
    }

    void StaminaComponent::Init()
    {
        // Ensure stamina is clamped on init
        m_stamina = AZ::GetClamp(m_stamina, 0.0f, m_maxStamina);
        m_wasDepleted = (m_stamina <= 0.0f);
        m_wasRestored = (m_stamina >= m_maxStamina);
    }

    void StaminaComponent::Activate()
    {
        StaminaRequestBus::Handler::BusConnect(GetEntityId());
        AZ::TickBus::Handler::BusConnect();
    }

    void StaminaComponent::Deactivate()
    {
        AZ::TickBus::Handler::BusDisconnect();
        StaminaRequestBus::Handler::BusDisconnect();
    }

    float StaminaComponent::GetStamina() const
    {
        return m_stamina;
    }

    float StaminaComponent::GetMaxStamina() const
    {
        return m_maxStamina;
    }

    bool StaminaComponent::SpendStamina(float amount)
    {
        if (amount <= 0.0f)
        {
            return false;
        }

        if (m_stamina < amount)
        {
            return false;
        }

        float oldStamina = m_stamina;
        m_stamina -= amount;
        m_timeSinceLastSpend = 0.0f;

        NotifyStaminaChanged(m_stamina, oldStamina);

        if (m_stamina <= 0.0f && !m_wasDepleted)
        {
            m_wasDepleted = true;
            m_wasRestored = false;
            StaminaNotificationBus::Event(GetEntityId(), &StaminaNotifications::OnStaminaDepleted);
        }

        return true;
    }

    void StaminaComponent::RegenerateStamina(float amount)
    {
        if (amount <= 0.0f)
        {
            return;
        }

        float oldStamina = m_stamina;
        m_stamina = AZ::GetMin(m_stamina + amount, m_maxStamina);

        NotifyStaminaChanged(m_stamina, oldStamina);

        if (m_stamina >= m_maxStamina && !m_wasRestored)
        {
            m_wasRestored = true;
            m_wasDepleted = false;
            StaminaNotificationBus::Event(GetEntityId(), &StaminaNotifications::OnStaminaRestored);
        }
    }

    void StaminaComponent::SetStamina(float value)
    {
        float oldStamina = m_stamina;
        m_stamina = AZ::GetClamp(value, 0.0f, m_maxStamina);

        NotifyStaminaChanged(m_stamina, oldStamina);

        if (m_stamina <= 0.0f && !m_wasDepleted)
        {
            m_wasDepleted = true;
            m_wasRestored = false;
            StaminaNotificationBus::Event(GetEntityId(), &StaminaNotifications::OnStaminaDepleted);
        }
        else if (m_stamina >= m_maxStamina && !m_wasRestored)
        {
            m_wasRestored = true;
            m_wasDepleted = false;
            StaminaNotificationBus::Event(GetEntityId(), &StaminaNotifications::OnStaminaRestored);
        }
    }

    void StaminaComponent::SetMaxStamina(float maxStamina)
    {
        if (maxStamina <= 0.0f)
        {
            return;
        }

        m_maxStamina = maxStamina;
        m_stamina = AZ::GetMin(m_stamina, m_maxStamina);

        StaminaNotificationBus::Event(GetEntityId(), &StaminaNotifications::OnMaxStaminaChanged, m_maxStamina);
    }

    bool StaminaComponent::IsStaminaDepleted() const
    {
        return m_stamina <= 0.0f;
    }

    float StaminaComponent::GetRegenRate() const
    {
        return m_regenRate;
    }

    void StaminaComponent::SetRegenRate(float rate)
    {
        m_regenRate = AZ::GetMax(rate, 0.0f);
    }

    float StaminaComponent::GetRegenDelay() const
    {
        return m_regenDelay;
    }

    void StaminaComponent::SetRegenDelay(float delay)
    {
        m_regenDelay = AZ::GetMax(delay, 0.0f);
    }

    void StaminaComponent::OnTick(float deltaTime, AZ::ScriptTimePoint /*time*/)
    {
        if (m_stamina >= m_maxStamina)
        {
            return;
        }

        m_timeSinceLastSpend += deltaTime;

        if (m_timeSinceLastSpend >= m_regenDelay)
        {
            float regenAmount = m_regenRate * deltaTime;
            RegenerateStamina(regenAmount);
        }
    }

    void StaminaComponent::NotifyStaminaChanged(float newStamina, float oldStamina)
    {
        if (!AZ::IsClose(newStamina, oldStamina, 0.001f))
        {
            StaminaNotificationBus::Event(GetEntityId(), &StaminaNotifications::OnStaminaChanged, newStamina, oldStamina);
        }
    }
} // namespace XXProject
