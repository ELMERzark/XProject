
#include <AzCore/Memory/SystemAllocator.h>
#include <AzCore/Module/Module.h>

#include "XXProjectSystemComponent.h"
#include "CombatSkills/ComboManagerComponent.h"
#include "CombatSkills/SkillActivatorComponent.h"
#include "CombatSkills/SkillComponent.h"
#include "StatsBalance/StatsBalanceGlue.h"
#include <XXProject/StaminaRegenConfigBus.h>
#include <XXProject/StatsNotificationBus.h>
#include <XXProject/StatsRequestBus.h>
#include <XXProject/PlayerStateNotificationBus.h>
#include <XXProject/PlayerInputRequestBus.h>
#include <CoreLoop/PlayerStateNotificationBusGlue.h>
#include <CoreLoop/PlayerInputRequestBusGlue.h>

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
                PlayerInputRequestBusGlue::CreateDescriptor(),
                PlayerStateNotificationBusGlue::CreateDescriptor(),
                StatsComponent::CreateDescriptor(),
                StatsBalanceGlueImpl::CreateDescriptor(),
                SkillComponent::CreateDescriptor(),
                SkillActivatorComponent::CreateDescriptor(),
                ComboManagerComponent::CreateDescriptor(),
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
