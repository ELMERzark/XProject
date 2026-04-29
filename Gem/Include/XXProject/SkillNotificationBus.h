#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/std/string/string.h>

namespace XXProject
{
    //! SkillNotificationBus: 技能状态变更的广播接口
    //! 技能系统组件（SkillComponent）当技能状态发生变化时通过此 Bus 通知所有监听者。
    //! 监听者包括：动画组件、特效组件、音频组件、以及需要感知技能状态的其他系统。
    class SkillNotificationBusTraits
        : public AZ::EBusTraits
    {
    public:
        // 多地址：按执行技能的实体 ID 路由
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Multiple;

        //! 技能开始释放
        //! @param skillName 技能标识符
        virtual void OnSkillStarted(const AZStd::string& skillName) {}

        //! 技能完成释放（自然结束）
        //! @param skillName 技能标识符
        virtual void OnSkillCompleted(const AZStd::string& skillName) {}

        //! 技能被中断或取消
        //! @param skillName 技能标识符
        virtual void OnSkillCancelled(const AZStd::string& skillName) {}

        //! 技能进入冷却
        //! @param skillName 技能标识符
        //! @param cooldownRemaining 剩余冷却时间（秒）
        virtual void OnSkillCooldownStarted(const AZStd::string& skillName, float cooldownRemaining) {}

        //! 技能冷却结束
        //! @param skillName 技能标识符
        virtual void OnSkillCooldownEnded(const AZStd::string& skillName) {}
    };

    using SkillNotificationBus = AZ::EBus<SkillNotificationBusTraits>;
} // namespace XXProject
