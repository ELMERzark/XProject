#include "HitFXComponent.h"

#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>

namespace XXProject
{
    void HitFXComponent::Reflect(AZ::ReflectContext* context)
    {
        if (auto* serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<HitFXComponent, AZ::Component>()
                ->Version(1)
                ;

            if (auto* editContext = serializeContext->GetEditContext())
            {
                editContext->Class<HitFXComponent>("HitFXComponent", "Handles hit visual effects")
                    ->ClassElement(AZ::Edit::ClassElements::EditorData, "")
                        ->Attribute(AZ::Edit::Attributes::AppearsInAddComponentMenu, AZ_CRC("Game"))
                        ->Attribute(AZ::Edit::Attributes::Category, "XXProject")
                    ;
            }
        }
    }

    void HitFXComponent::Init()
    {
    }

    void HitFXComponent::Activate()
    {
    }

    void HitFXComponent::Deactivate()
    {
    }

    void HitFXComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC("HitFXService"));
    }

    void HitFXComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC("HitFXService"));
    }

    void HitFXComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        AZ_UNUSED(required);
    }

    void HitFXComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        AZ_UNUSED(dependent);
    }
} // namespace XXProject
