#pragma once

#include <AzCore/EBus/EBus.h>

namespace XXProject
{
    //! Internal glue interface to connect StatsBalance EBuses to the component system.
    //! Handles registration of EBus handlers and default implementations.
    class StatsBalanceGlueTraits
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusHandlerPolicy HandlerPolicy = AZ::EBusHandlerPolicy::Single;
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::Single;

        virtual ~StatsBalanceGlueTraits() = default;

        //! Initialize the glue system with default values.
        virtual void Initialize() = 0;
    };

    using StatsBalanceGlueBus = AZ::EBus<StatsBalanceGlueTraits>;
} // namespace XXProject
