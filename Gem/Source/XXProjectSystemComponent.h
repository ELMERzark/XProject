
#pragma once

#include <AzCore/Component/Component.h>

#include <XXProject/XXProjectBus.h>

namespace XXProject
{
    class XXProjectSystemComponent
        : public AZ::Component
        , protected XXProjectRequestBus::Handler
    {
    public:
        AZ_COMPONENT_DECL(XXProjectSystemComponent);

        static void Reflect(AZ::ReflectContext* context);

        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

        XXProjectSystemComponent();
        ~XXProjectSystemComponent();

    protected:
        ////////////////////////////////////////////////////////////////////////
        // XXProjectRequestBus interface implementation

        ////////////////////////////////////////////////////////////////////////

        ////////////////////////////////////////////////////////////////////////
        // AZ::Component interface implementation
        void Init() override;
        void Activate() override;
        void Deactivate() override;
        ////////////////////////////////////////////////////////////////////////
    };
}
