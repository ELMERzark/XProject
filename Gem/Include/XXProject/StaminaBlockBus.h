#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/std/string/string.h>

namespace XXProject
{
    //! StaminaBlockBus: 体力消耗约束与动作阻断接口
    //! 任何需要消耗体力的动作（攻击、闪避、冲刺等）通过此 Bus 验证体力是否充足，
    //! 并在动作完成后扣除体力。体力恢复系统也会监听此 Bus 来暂停恢复。
    class StaminaBlockBusTraits
        : public AZ::EBusTraits
    {
    public:
        // 单地址：只有一个 StaminaComponent 处理所有体力相关逻辑
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::Single;
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single;

        //! 尝试消耗指定量的体力
        //! @param cost 需要消耗的体力值
        //! @return true 如果体力足够且已扣除，false 如果体力不足（动作应被阻断）
        virtual bool TryConsumeStamina(float cost) = 0;

        //! 查询当前体力值
        //! @return 当前剩余体力
        virtual float GetCurrentStamina() const = 0;

        //! 查询最大体力值
        //! @return 最大体力上限
        virtual float GetMaxStamina() const = 0;

        //! 通知体力恢复暂停/恢复
        //! @param shouldPause true 暂停恢复，false 恢复自动恢复
        virtual void SetStaminaRegenPaused(bool shouldPause) = 0;

        //! 检查当前体力是否足够支付指定消耗
        //! @param cost 预期的体力消耗值
        //! @return true 如果足够
        virtual bool CanAffordCost(float cost) const = 0;
    };

    using StaminaBlockBus = AZ::EBus<StaminaBlockBusTraits>;

    //! StaminaNotificationBus: 体力值变化的广播
    //! 用于 UI、反馈系统监听体力变化
    class StaminaNotificationBusTraits
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;

        virtual void OnStaminaChanged(float currentStamina, float maxStamina) {}
        virtual void OnStaminaDepleted() {} // 体力耗尽时触发
        virtual void OnStaminaRegenPaused(bool paused) {}
    };

    using StaminaNotificationBus = AZ::EBus<StaminaNotificationBusTraits>;
} // namespace XXProject
