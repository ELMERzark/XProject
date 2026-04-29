#include "StatsBalanceGlue.h"

#include <XXProject/StatsRequestBus.h>
#include <XXProject/StatsNotificationBus.h>
#include <XXProject/StaminaRegenConfigBus.h>

#include <AzCore/Component/ComponentApplicationBus.h>
#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Memory/SystemAllocator.h>

namespace XXProject
{
    //! Default implementation for StatsBalanceGlueBus.
    class StatsBalanceGlueImpl final
        : public StatsBalanceGlueBus::Handler
    {
    public:
        AZ_CLASS_ALLOCATOR(StatsBalanceGlueImpl, AZ::SystemAllocator);

        StatsBalanceGlueImpl() = default;
        ~StatsBalanceGlueImpl() override = default;

        void Initialize() override
        {
            // Register all StatsBalance related EBus handlers.
            // This ensures that queries to StatsRequestBus, StatsNotificationBus, and
            // StaminaRegenConfigBus work correctly at runtime.
            
            auto* serializeContext = AZ::Interface<AZ::ComponentApplicationRequests>::Get();
            if (serializeContext)
            {
                // No direct registration needed at glue level;
                // actual handlers are registered by StatsComponent.
            }
        }
    };

    void ActivateStatsBalanceGlue()
    {
        auto* impl = aznew StatsBalanceGlueImpl();
        impl->Initialize();
        StatsBalanceGlueBus::Handler::BusConnect();
    }

    void DeactivateStatsBalanceGlue()
    {
        StatsBalanceGlueBus::Handler::BusDisconnect();
    }
} // namespace XXProject
