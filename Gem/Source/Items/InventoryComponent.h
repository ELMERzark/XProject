#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/std/containers/vector.h>
#include <AzCore/std/string/string.h>
#include <XXProject/InventoryBus.h>

namespace XXProject
{
    class InventoryComponent
        : public AZ::Component
        , protected InventoryRequestBus::Handler
    {
    public:
        AZ_COMPONENT(InventoryComponent, "{E5F6A7B8-C9D0-1234-5678-9ABCDEF01234}");

        InventoryComponent() = default;
        ~InventoryComponent() override = default;

        // AZ::Component overrides
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        static void Reflect(AZ::ReflectContext* context);
        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

    protected:
        // InventoryRequestBus::Handler overrides
        bool AddItem(AZ::EntityId itemId) override;
        bool RemoveItem(AZ::EntityId itemId) override;
        int GetItemCount(AZ::EntityId itemId) const override;
        int GetOccupiedSlots() const override;
        int GetCapacity() const override;
        void SetCapacity(int capacity) override;
        bool HasRoomFor(AZ::EntityId itemId) const override;
        bool ContainsItem(AZ::EntityId itemId) const override;
        AZStd::vector<AZ::EntityId> GetAllItems() const override;

    private:
        // Internal storage: list of item entity IDs in the inventory
        AZStd::vector<AZ::EntityId> m_items;

        // Maximum number of slots (0 means unlimited)
        int m_capacity = 20;

        // Track whether the inventory was previously full to fire notifications
        bool m_wasFull = false;
    };
} // namespace XXProject
