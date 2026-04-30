#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/TickBus.h>
#include <AzCore/Component/EntityId.h>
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
        AZ_COMPONENT(AIPerceptionComponent, "{F13DFF5B-EC25-4F5D-B7AC-68B8FC1607D4}");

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

        //! Get the world position of this entity.
        AZ::Vector3 GetEntityPosition() const;

        //! Get the forward direction of this entity.
        AZ::Vector3 GetEntityForward() const;

        // Configuration parameters exposed to Editor
        float m_detectionRange = 15.0f;
        float m_fieldOfViewDegrees = 90.0f;
        float m_tickInterval = 0.2f; // Check every 0.2 seconds

        // Runtime state
        AZStd::vector<AZ::EntityId> m_spottedPlayers;
        float m_timeSinceLastTick = 0.0f;
    };
} // namespace XXProject
