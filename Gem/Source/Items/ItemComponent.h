#pragma once

#include <AzCore/Component/Component.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/std/string/string.h>
#include <XXProject/ItemBus.h>

namespace XXProject
{
    //! Component that represents an item entity.
    //! Handles ItemRequestBus requests (UseItem, DropItem, etc.)
    //! and fires ItemNotificationBus events when item state changes.
    class ItemComponent
        : public AZ::Component
        , public ItemRequestBus::Handler
    {
    public:
        AZ_COMPONENT(ItemComponent, "{A1B2C3D4-E5F6-7890-ABCD-EF1234567896}");

        ItemComponent();
        ~ItemComponent() override = default;

        // AZ::Component overrides
        void Init() override;
        void Activate() override;
        void Deactivate() override;

        static void Reflect(AZ::ReflectContext* context);

        static void GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided);
        static void GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible);
        static void GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required);
        static void GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent);

        // ItemRequestBus::Handler overrides
        void UseItem() override;
        void DropItem() override;
        AZStd::string GetItemName() const override;
        int GetStackCount() const override;
        void SetStackCount(int count) override;
        int GetMaxStackSize() const override;
        bool IsStackable() const override;
        float GetWeight() const override;
        int GetValue() const override;
        AZStd::string GetItemType() const override;

    private:
        //! Display name of the item.
        AZStd::string m_itemName = "Default Item";

        //! Current stack count (for stackable items).
        int m_stackCount = 1;

        //! Maximum stack size (0 means not stackable).
        int m_maxStackSize = 0;

        //! Whether the item can be stacked.
        bool m_isStackable = false;

        //! Weight of the item.
        float m_weight = 0.0f;

        //! Value of the item (e.g., gold cost).
        int m_value = 0;

        //! Type identifier (e.g., "Weapon", "Consumable", "Key").
        AZStd::string m_itemType = "Misc";
    };
} // namespace XXProject
