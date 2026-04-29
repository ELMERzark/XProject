#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/std/string/string.h>

namespace XXProject
{
    //! SkillRequestBus: 技能释放与取消的请求接口
    //! 任何希望触发技能释放的组件（如 PlayerControllerComponent、AI 组件）通过此 Bus 发出请求。
    //! 技能系统组件（SkillComponent）作为 handler 处理请求。
    class SkillRequestBusTraits
        : public AZ::EBusTraits
    {
    public:
        // 单地址：请求者发送给拥有 SkillComponent 的实体
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::Single;
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single;

        //! 请求释放一个技能
        //! @param skillName 技能标识符（如 "basic_attack", "dodge"）
        //! @return true 如果技能成功开始释放，false 如果被拒绝（冷却中/体力不足等）
        virtual bool RequestSkill(const AZStd::string& skillName) = 0;

        //! 取消当前正在释放的技能
        virtual void CancelCurrentSkill() = 0;

        //! 检查特定技能是否可用
        //! @param skillName 技能标识符
        //! @return true 如果技能当前可释放（不在冷却，且满足条件）
        virtual bool IsSkillAvailable(const AZStd::string& skillName) const = 0;
    };

    using SkillRequestBus = AZ::EBus<SkillRequestBusTraits>;
} // namespace XXProject
