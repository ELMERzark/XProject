#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/Component/TransformBus.h>
#include <AzCore/Math/Vector3.h>
#include <AzCore/std/containers/vector.h>
#include <XXProject/AIPerceptionBus.h>

namespace XXProject
{
    class AIPerceptionComponent
        : public AZ::Component
        , public AZ::TickBus::Handler
    {
    public:
        AZ_COMPONENT(AIPerceptionComponent, "{27970A8B-D4EB-440B-A810-2ACE6CE05EB9}");

        AIPerceptionComponent() = default;
        ~AIPerceptionComponent() override = default;

        // AZ::Component overrides
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        // AZ::TickBus::Handler
        void OnTick(float deltaTime, AZ::ScriptTimePoint time) override;

        static void Reflect(AZ::ReflectContext* context);

        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

    private:
        //! Check if a target entity is within detection range and field of view.
        bool IsTargetInPerceptionRange(AZ::EntityId targetId) const;

        //! Check if a target entity is within field of view.
        bool IsTargetInFieldOfView(AZ::EntityId targetId) const;

        //! The set of currently detected player entities.
        AZStd::vector<AZ::EntityId> m_detectedPlayers;

        //! Detection range in meters.
        float m_detectionRange = 15.0f;

        //! Field of view angle in degrees.
        float m_fieldOfView = 90.0f;

        //! Tick interval in seconds for perception checks.
        float m_perceptionTickInterval = 0.2f;

        //! Accumulated time since last perception check.
        float m_accumulatedTime = 0.0f;

        //! List of player entity IDs to check against (populated externally or via tag).
        AZStd::vector<AZ::EntityId> m_playerEntities;
    };
} // namespace XXProject
