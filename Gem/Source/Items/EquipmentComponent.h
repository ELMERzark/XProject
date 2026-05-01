#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/std/string/string.h>
#include <AzCore/std/containers/vector.h>
#include <AzCore/std/containers/unordered_map.h>
#include <XXProject/EquipmentBus.h>

namespace XXProject
{
    class EquipmentComponent
        : public AZ::Component
        , public EquipmentRequestBus::Handler
    {
    public:
        AZ_COMPONENT(EquipmentComponent, "{E3F4A5B6-C7D8-4901-2345-6789ABCDEF02}");

        EquipmentComponent() = default;
        ~EquipmentComponent() override = default;

        // AZ::Component overrides
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        static void Reflect(AZ::ReflectContext* context);
        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

        // EquipmentRequestBus overrides
        bool EquipItem(AZ::EntityId itemId, const AZStd::string& slotName) override;
        bool UnequipItem(const AZStd::string& slotName) override;
        AZ::EntityId GetEquippedItem(const AZStd::string& slotName) const override;
        AZStd::vector<AZStd::pair<AZStd::string, AZ::EntityId>> GetEquippedItems() const override;
        bool IsSlotOccupied(const AZStd::string& slotName) const override;
        AZStd::vector<AZStd::string> GetSlotNames() const override;
        int GetEquippedCount() const override;

    private:
        //! Map of slot name to equipped item entity ID (invalid if empty)
        AZStd::unordered_map<AZStd::string, AZ::EntityId> m_equippedSlots;

        //! List of valid slot names (configured in editor)
        AZStd::vector<AZStd::string> m_slotNames;
    };
} // namespace XXProject
