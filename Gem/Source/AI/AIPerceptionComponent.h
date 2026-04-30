#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/Math/Vector3.h>
#include <AzCore/std/containers/vector.h>
#include <XXProject/AIPerceptionBus.h>

namespace XXProject
{
    //! Component that detects players entering/exiting a perception range.
    //! Broadcasts OnPlayerSpotted / OnPlayerLost via AIPerceptionNotificationBus.
    class AIPerceptionComponent
        : public AZ::Component
        , public AZ::TickBus::Handler
    {
    public:
        AZ_COMPONENT(AIPerceptionComponent, "{2DB782E2-4FAA-44A7-8752-75929816A114}");

        AIPerceptionComponent() = default;
        ~AIPerceptionComponent() override = default;

        // AZ::Component overrides
        void Activate() override;
        void Deactivate() override;

        static void Reflect(AZ::ReflectContext* context);

        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

    private:
        // AZ::TickBus::Handler
        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;

        //! Check if a target entity is within detection range and field of view.
        bool IsTargetInPerceptionRange(AZ::EntityId targetId) const;

        //! Current set of detected player entities.
        AZStd::vector<AZ::EntityId> m_detectedPlayers;

        //! Detection range in meters.
        float m_detectionRange = 15.0f;

        //! Field of view angle in degrees (0-360).
        float m_fieldOfView = 90.0f;

        //! Tick interval in seconds (0 = every tick).
        float m_tickInterval = 0.1f;

        //! Accumulated time since last perception check.
        float m_accumulatedTime = 0.0f;
    };
} // namespace XXProject
