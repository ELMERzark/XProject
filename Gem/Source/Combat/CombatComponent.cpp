#include "CombatComponent.h"
#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Component/Entity.h>
#include <AzFramework/Input/Channels/InputChannel.h>
#include <AzFramework/Input/Devices/Keyboard/InputDeviceKeyboard.h>
#include <AzFramework/Input/Devices/Mouse/InputDeviceMouse.h>

namespace XXProject
{
    CombatComponent::CombatComponent()
    {
        m_currentHealth = m_maxHealth;
    }

    void CombatComponent::Init()
    {
    }

    void CombatComponent::Activate()
    {
        AZ::TickBus::Handler::BusConnect();
        AzFramework::InputChannelEventListener::BusConnect();
        CombatRequestBus::Handler::BusConnect(GetEntityId());
    }

    void CombatComponent::Deactivate()
    {
        CombatRequestBus::Handler::BusDisconnect();
        AzFramework::InputChannelEventListener::BusDisconnect();
        AZ::TickBus::Handler::BusDisconnect();
    }

    void CombatComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<CombatComponent, AZ::Component>()
                ->Version(1)
                ->Field("MaxHealth", &CombatComponent::m_maxHealth)
                ->Field("AttackDamage", &CombatComponent::m_attackDamage)
                ->Field("AttackStaminaCost", &CombatComponent::m_attackStaminaCost)
                ->Field("BlockStaminaCostPerSecond", &CombatComponent::m_blockStaminaCostPerSecond)
                ->Field("BlockDamageReduction", &CombatComponent::m_blockDamageReduction)
                ->Field("AttackCooldown", &CombatComponent::m_attackCooldown)
                ;

            if (auto editContext = serializeContext->GetEditContext())
            {
                editContext->Class<CombatComponent>("Combat Component", "Handles attack, block, and hit reactions")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game", 0x232b318c))
                        ->Attribute(AZ::Edit::Attributes::AutoExpand, true)
                    ->DataElement(AZ::Edit::UIHandlers::Default, &CombatComponent::m_maxHealth, "Max Health", "Maximum health points")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &CombatComponent::m_attackDamage, "Attack Damage", "Damage dealt per attack")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &CombatComponent::m_attackStaminaCost, "Attack Stamina Cost", "Stamina consumed per attack")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &CombatComponent::m_blockStaminaCostPerSecond, "Block Stamina Cost/s", "Stamina consumed per second while blocking")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &CombatComponent::m_blockDamageReduction, "Block Damage Reduction", "Fraction of damage absorbed when blocking (0-1)")
                    ->DataElement(AZ::Edit::UIHandlers::Default, &CombatComponent::m_attackCooldown, "Attack Cooldown", "Seconds between attacks")
                    ;
            }
        }
    }

    void CombatComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC("CombatService", 0x6b2c5a3d));
    }

    void CombatComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC("CombatService", 0x6b2c5a3d));
    }

    void CombatComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        required.push_back(AZ_CRC("StaminaService", 0x8a7b3c2d));
    }

    void CombatComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        dependent.push_back(AZ_CRC("StaminaService", 0x8a7b3c2d));
    }

    bool CombatComponent::OnInputChannelEventFiltered(const AzFramework::InputChannel& inputChannel)
    {
        // Only process keyboard and mouse input
        if (inputChannel.GetInputDevice().GetInputDeviceId() != AzFramework::InputDeviceKeyboard::Id &&
            inputChannel.GetInputDevice().GetInputDeviceId() != AzFramework::InputDeviceMouse::Id)
        {
            return false;
        }

        const AzFramework::InputChannelId& channelId = inputChannel.GetInputChannelId();
        float value = inputChannel.GetValue();

        // Attack on left mouse button or space key
        if (channelId == AzFramework::InputDeviceMouse::Button::Left ||
            channelId == AzFramework::InputDeviceKeyboard::Key::EditSpace)
        {
            if (value > 0.5f)
            {
                HandleAttack();
                return true;
            }
        }

        // Block toggle on right mouse button or B key
        if (channelId == AzFramework::InputDeviceMouse::Button::Right ||
            channelId == AzFramework::InputDeviceKeyboard::Key::AlphanumericB)
        {
            if (value > 0.5f)
            {
                HandleBlockToggle();
                return true;
            }
        }

        return false;
    }

    void CombatComponent::OnTick(float deltaTime, [[maybe_unused]] AZ::ScriptTimePoint time)
    {
        // Update attack cooldown
        if (!m_canAttack)
        {
            m_attackCooldownTimer -= deltaTime;
            if (m_attackCooldownTimer <= 0.0f)
            {
                m_canAttack = true;
                m_attackCooldownTimer = 0.0f;
            }
        }

        // Consume stamina while blocking
        if (m_isBlocking)
        {
            float staminaCost = m_blockStaminaCostPerSecond * deltaTime;
            if (!ConsumeStamina(staminaCost))
            {
                // Out of stamina, force block off
                m_isBlocking = false;
                CombatNotificationBus::Event(GetEntityId(), &CombatNotificationBus::Events::OnBlockEnded);
            }
        }
    }

    void CombatComponent::PerformAttack()
    {
        HandleAttack();
    }

    void CombatComponent::ToggleBlock()
    {
        HandleBlockToggle();
    }

    void CombatComponent::TakeHit(float damage)
    {
        ApplyDamage(damage);
    }

    bool CombatComponent::IsBlocking() const
    {
        return m_isBlocking;
    }

    float CombatComponent::GetCurrentHealth() const
    {
        return m_currentHealth;
    }

    float CombatComponent::GetMaxHealth() const
    {
        return m_maxHealth;
    }

    void CombatComponent::HandleAttack()
    {
        if (!m_canAttack)
        {
            return;
        }

        // Check stamina
        if (!ConsumeStamina(m_attackStaminaCost))
        {
            return;
        }

        m_canAttack = false;
        m_attackCooldownTimer = m_attackCooldown;

        // Notify attack
        CombatNotificationBus::Event(GetEntityId(), &CombatNotificationBus::Events::OnAttackPerformed, m_attackDamage);
    }

    void CombatComponent::HandleBlockToggle()
    {
        m_isBlocking = !m_isBlocking;

        if (m_isBlocking)
        {
            CombatNotificationBus::Event(GetEntityId(), &CombatNotificationBus::Events::OnBlockStarted);
        }
        else
        {
            CombatNotificationBus::Event(GetEntityId(), &CombatNotificationBus::Events::OnBlockEnded);
        }
    }

    void CombatComponent::ApplyDamage(float damage)
    {
        float actualDamage = damage;

        if (m_isBlocking)
        {
            actualDamage *= (1.0f - m_blockDamageReduction);
        }

        m_currentHealth -= actualDamage;
        if (m_currentHealth < 0.0f)
        {
            m_currentHealth = 0.0f;
        }

        CombatNotificationBus::Event(GetEntityId(), &CombatNotificationBus::Events::OnHitReceived, actualDamage);

        if (m_currentHealth <= 0.0f)
        {
            CombatNotificationBus::Event(GetEntityId(), &CombatNotificationBus::Events::OnDeath);
        }
    }

    bool CombatComponent::ConsumeStamina(float amount)
    {
        bool success = false;
        StaminaRequestBus::EventResult(success, GetEntityId(), &StaminaRequestBus::Events::SpendStamina, amount);
        return success;
    }
} // namespace XXProject
