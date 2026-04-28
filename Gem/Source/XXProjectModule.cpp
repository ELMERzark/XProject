
#include <AzCore/Memory/SystemAllocator.h>
#include <AzCore/Module/Module.h>

#include "XXProjectSystemComponent.h"
#include "Gameplay/HealthComponent.h"
#include "Gameplay/CombatComponent.h"
#include "Gameplay/PlayerControllerComponent.h"
#include <Gameplay/CombatComponent.h>
#include <Gameplay/PlayerControllerComponent.h>

#include <XXProject/XXProjectTypeIds.h>

namespace XXProject
{
    class XXProjectModule
        : public AZ::Module
    {
    public:
        AZ_RTTI(XXProjectModule, XXProjectModuleTypeId, AZ::Module);
        AZ_CLASS_ALLOCATOR(XXProjectModule, AZ::SystemAllocator);

        XXProjectModule()
            : AZ::Module()
        {
            // Push results of [MyComponent]::CreateDescriptor() into m_descriptors here.
            m_descriptors.insert(m_descriptors.end(), {
                PlayerControllerComponent::CreateDescriptor(),
                CombatComponent::CreateDescriptor(),
                HealthComponent::CreateDescriptor(),
                XXProjectSystemComponent::CreateDescriptor(),
            });
        }

        /**
         * Add required SystemComponents to the SystemEntity.
         */
        AZ::ComponentTypeList GetRequiredSystemComponents() const override
        {
            return AZ::ComponentTypeList{
                azrtti_typeid<XXProjectSystemComponent>(),
            };
        }
    };
}// namespace XXProject

#if defined(O3DE_GEM_NAME)
AZ_DECLARE_MODULE_CLASS(AZ_JOIN(Gem_, O3DE_GEM_NAME), XXProject::XXProjectModule)
#else
AZ_DECLARE_MODULE_CLASS(Gem_XXProject, XXProject::XXProjectModule)
#endif
