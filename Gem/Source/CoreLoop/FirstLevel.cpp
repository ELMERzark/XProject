#include <AzCore/Component/Entity.h>
#include <AzCore/Component/ComponentApplicationBus.h>
#include <AzCore/Serialization/ObjectStream.h>
#include <AzCore/IO/FileIO.h>
#include <AzCore/IO/SystemFile.h>
#include <AzCore/Serialization/SerializeContext.h>
#include <AzCore/Serialization/EditContext.h>
#include <AzCore/Component/EntityUtils.h>
#include <AzCore/Component/TransformBus.h>
#include <AzCore/Math/Transform.h>
#include <AzCore/Math/Vector3.h>
#include <AzCore/std/string/string.h>
#include <AzCore/std/containers/vector.h>
#include <AzCore/Component/EntityId.h>

namespace XXProject
{
    //! Creates the V8-hybrid test scene entities in the First level.
    //! This function creates 5 entities using entity_create only (no components, no prefabs):
    //! M6_Spawn at (0,0,0), M6_Wall_N at (0,5,0), M6_Wall_S at (0,-5,0),
    //! M6_Wall_E at (5,0,0), M6_Wall_W at (-5,0,0).
    void CreateV8HybridTestScene()
    {
        AZ::EntityId spawnId;
        AZ::EntityId wallNId;
        AZ::EntityId wallSId;
        AZ::EntityId wallEId;
        AZ::EntityId wallWId;

        // Create M6_Spawn at (0,0,0)
        {
            auto* entity = aznew AZ::Entity("M6_Spawn");
            entity->CreateComponent<AZ::TransformComponent>();
            entity->Init();
            entity->Activate();
            AZ::TransformBus::Event(entity->GetId(), &AZ::TransformBus::Events::SetWorldTranslation, AZ::Vector3(0.0f, 0.0f, 0.0f));
            spawnId = entity->GetId();
        }

        // Create M6_Wall_N at (0,5,0)
        {
            auto* entity = aznew AZ::Entity("M6_Wall_N");
            entity->CreateComponent<AZ::TransformComponent>();
            entity->Init();
            entity->Activate();
            AZ::TransformBus::Event(entity->GetId(), &AZ::TransformBus::Events::SetWorldTranslation, AZ::Vector3(0.0f, 5.0f, 0.0f));
            wallNId = entity->GetId();
        }

        // Create M6_Wall_S at (0,-5,0)
        {
            auto* entity = aznew AZ::Entity("M6_Wall_S");
            entity->CreateComponent<AZ::TransformComponent>();
            entity->Init();
            entity->Activate();
            AZ::TransformBus::Event(entity->GetId(), &AZ::TransformBus::Events::SetWorldTranslation, AZ::Vector3(0.0f, -5.0f, 0.0f));
            wallSId = entity->GetId();
        }

        // Create M6_Wall_E at (5,0,0)
        {
            auto* entity = aznew AZ::Entity("M6_Wall_E");
            entity->CreateComponent<AZ::TransformComponent>();
            entity->Init();
            entity->Activate();
            AZ::TransformBus::Event(entity->GetId(), &AZ::TransformBus::Events::SetWorldTranslation, AZ::Vector3(5.0f, 0.0f, 0.0f));
            wallEId = entity->GetId();
        }

        // Create M6_Wall_W at (-5,0,0)
        {
            auto* entity = aznew AZ::Entity("M6_Wall_W");
            entity->CreateComponent<AZ::TransformComponent>();
            entity->Init();
            entity->Activate();
            AZ::TransformBus::Event(entity->GetId(), &AZ::TransformBus::Events::SetWorldTranslation, AZ::Vector3(-5.0f, 0.0f, 0.0f));
            wallWId = entity->GetId();
        }

        // Verify all entities were created and positioned correctly
        AZ::Vector3 spawnPos;
        AZ::TransformBus::EventResult(spawnPos, spawnId, &AZ::TransformBus::Events::GetWorldTranslation);
        AZ_Assert(spawnPos.IsClose(AZ::Vector3(0.0f, 0.0f, 0.0f)), "M6_Spawn position mismatch");

        AZ::Vector3 wallNPos;
        AZ::TransformBus::EventResult(wallNPos, wallNId, &AZ::TransformBus::Events::GetWorldTranslation);
        AZ_Assert(wallNPos.IsClose(AZ::Vector3(0.0f, 5.0f, 0.0f)), "M6_Wall_N position mismatch");

        AZ::Vector3 wallSPos;
        AZ::TransformBus::EventResult(wallSPos, wallSId, &AZ::TransformBus::Events::GetWorldTranslation);
        AZ_Assert(wallSPos.IsClose(AZ::Vector3(0.0f, -5.0f, 0.0f)), "M6_Wall_S position mismatch");

        AZ::Vector3 wallEPos;
        AZ::TransformBus::EventResult(wallEPos, wallEId, &AZ::TransformBus::Events::GetWorldTranslation);
        AZ_Assert(wallEPos.IsClose(AZ::Vector3(5.0f, 0.0f, 0.0f)), "M6_Wall_E position mismatch");

        AZ::Vector3 wallWPos;
        AZ::TransformBus::EventResult(wallWPos, wallWId, &AZ::TransformBus::Events::GetWorldTranslation);
        AZ_Assert(wallWPos.IsClose(AZ::Vector3(-5.0f, 0.0f, 0.0f)), "M6_Wall_W position mismatch");
    }
} // namespace XXProject
