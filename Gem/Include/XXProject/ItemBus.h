#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>

namespace XXProject
{
    //! Per-entity item request interface. Handlers are bound to an
    //! EntityId; callers issue ``ItemRequestBus::Event(target, &fn, ...)``.
    class ItemRequests
        : public AZ::EBusTraits
    {
    public:
        // O3DE EBus convention: traits live on the *interface* (this class),
        // not on the derived bus alias — AZ::EBus<ItemRequests> reads them
        // from ItemRequests:: at template instantiation.
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        AZ_RTTI(ItemRequests, "{FBD42F48-1B4C-48D8-920D-941373E32E72}");

        virtual ~ItemRequests() = default;

        //! Use the item (e.g., consume a potion, activate a tool).
        virtual void UseItem() = 0;

        //! Drop the item from the entity's inventory.
        virtual void DropItem() = 0;

        //! Get the item's display name.
        virtual AZStd::string GetItemName() const = 0;

        //! Get the item's stack count (for stackable items).
        virtual int GetStackCount() const = 0;

        //! Set the item's stack count.
        virtual void SetStackCount(int count) = 0;

        //! Get the item's maximum stack size.
        virtual int GetMaxStackSize() const = 0;

        //! Whether the item is stackable.
        virtual bool IsStackable() const = 0;

        //! Get the item's weight.
        virtual float GetWeight() const = 0;

        //! Get the item's value (e.g., gold cost).
        virtual int GetValue() const = 0;

        //! Get the item's type identifier (e.g., "Weapon", "Consumable", "Key").
        virtual AZStd::string GetItemType() const = 0;
    };

    using ItemRequestBus = AZ::EBus<ItemRequests>;

    //! Per-entity item notification interface. Listeners bind to a target
    //! EntityId and receive events as that entity's item state changes.
    class ItemNotifications
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        AZ_RTTI(ItemNotifications, "{B2C3D4E5-F6A7-8901-ABCD-EF1234567893}");

        virtual ~ItemNotifications() = default;

        //! Fired when the item is used.
        virtual void OnItemUsed() = 0;

        //! Fired when the item is dropped.
        virtual void OnItemDropped() = 0;

        //! Fired when the item's stack count changes.
        virtual void OnStackCountChanged(int newCount, int oldCount) = 0;

        //! Fired when the item is picked up by an entity.
        virtual void OnItemPickedUp(AZ::EntityId pickerId) = 0;
    };

    using ItemNotificationBus = AZ::EBus<ItemNotifications>;
} // namespace XXProject
