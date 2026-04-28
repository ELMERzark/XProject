#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TransformBus.h>
#include <AzCore/EBus/EBus.h>

#include "CombatBus.h"

namespace XXProject
{
    class CombatComponent
        : public AZ::Component
        , protected CombatRequestBus::Handler
    {
    public:
        AZ_COMPONENT(CombatComponent, CombatComponentTypeId);

        static void Reflect(AZ::ReflectContext* context);
        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

        CombatComponent() = default;
        ~CombatComponent() override = default;

        void Init() override;
        void Activate() override;
        void Deactivate() override;

        // CombatRequestBus interface
        void Attack() override;

    private:
        //! Maximum attack range in meters.
        float m_attackRange = 2.0f;
    };
} // namespace XXProject
