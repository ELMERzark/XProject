#pragma once

#include <AzCore/Component/Component.h>

namespace XXProject
{
    class HealthComponent
        : public AZ::Component
    {
    public:
        AZ_COMPONENT(HealthComponent, HealthComponentTypeId);

        static void Reflect(AZ::ReflectContext* context);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);

        HealthComponent() = default;
        virtual ~HealthComponent() = default;

        // AZ::Component
        void Init() override {};
        void Activate() override;
        void Deactivate() override;

        // 公共 API（未来可通过 EBus 暴露）
        void TakeDamage(float damage);
        float GetCurrentHealth() const { return m_currentHealth; }

        // 为编辑器暴露的属性
        float m_maxHealth = 3.0f; // 目标的生命值

    private:
        float m_currentHealth = 0.0f;
    };

    // 健康事件
    class HealthNotifications
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single;
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        virtual void OnHealthZero() {}
        virtual void OnDamageTaken(float newHealth) {}
    };
    using HealthNotificationBus = AZ::EBus<HealthNotifications>;

} // namespace XXProject