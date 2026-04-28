#include "Gameplay/HealthComponent.h"
#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>

namespace XXProject
{
    void HealthComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<HealthComponent, AZ::Component>()
                ->Version(1)
                ->Field("MaxHealth", &HealthComponent::m_maxHealth);

            if (auto editContext = serializeContext->GetEditContext())
            {
                editContext->Class<HealthComponent>("Health", "Manages health and death.")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game", 0x232b318c))
                    ->DataElement(nullptr, &HealthComponent::m_maxHealth, "Max Health", "Maximum health of the entity.");
            }
        }
    }

    void HealthComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        // 生命值组件可以附加在任何具有 Transform 组件的实体上
        required.push_back(AZ_CRC("TransformService", 0x232b318c));
    }

    void HealthComponent::Activate()
    {
        m_currentHealth = m_maxHealth;
    }

    void HealthComponent::Deactivate()
    {
    }

    void HealthComponent::TakeDamage(float damage)
    {
        if (m_currentHealth <= 0.0f)
        {
            return; // 已经死了
        }

        m_currentHealth -= damage;

        // 广播事件
        HealthNotificationBus::Event(GetEntityId(), &HealthNotificationBus::Events::OnDamageTaken, m_currentHealth);

        if (m_currentHealth <= 0.0f)
        {
            m_currentHealth = 0.0f;
            HealthNotificationBus::Event(GetEntityId(), &HealthNotificationBus::Events::OnHealthZero);
        }
    }
} // namespace XXProject