
#include <AzCore/Serialization/SerializeContext.h>

#include "XXProjectSystemComponent.h"

#include <XXProject/XXProjectTypeIds.h>

namespace XXProject
{
    AZ_COMPONENT_IMPL(XXProjectSystemComponent, "XXProjectSystemComponent",
        XXProjectSystemComponentTypeId);

    void XXProjectSystemComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<XXProjectSystemComponent, AZ::Component>()
                ->Version(0)
                ;
        }
    }

    void XXProjectSystemComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC_CE("XXProjectService"));
    }

    void XXProjectSystemComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC_CE("XXProjectService"));
    }

    void XXProjectSystemComponent::GetRequiredServices([[maybe_unused]] AZ::ComponentDescriptor::DependencyArrayType& required)
    {
    }

    void XXProjectSystemComponent::GetDependentServices([[maybe_unused]] AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
    }

    XXProjectSystemComponent::XXProjectSystemComponent()
    {
        if (XXProjectInterface::Get() == nullptr)
        {
            XXProjectInterface::Register(this);
        }
    }

    XXProjectSystemComponent::~XXProjectSystemComponent()
    {
        if (XXProjectInterface::Get() == this)
        {
            XXProjectInterface::Unregister(this);
        }
    }

    void XXProjectSystemComponent::Init()
    {
    }

    void XXProjectSystemComponent::Activate()
    {
        XXProjectRequestBus::Handler::BusConnect();
    }

    void XXProjectSystemComponent::Deactivate()
    {
        XXProjectRequestBus::Handler::BusDisconnect();
    }
}
