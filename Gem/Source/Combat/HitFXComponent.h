#pragma once

#include <AzCore/Component/Component.h>

namespace XXProject
{
    class HitFXComponent
        : public AZ::Component
    {
    public:
        AZ_COMPONENT(HitFXComponent, "{A1B2C3D5-E5F6-4789-9012-3456789AB001}");

        static void Reflect(AZ::ReflectContext* context);

        // AZ::Component overrides
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

    private:
        // No member variables yet
    };
} // namespace XXProject
