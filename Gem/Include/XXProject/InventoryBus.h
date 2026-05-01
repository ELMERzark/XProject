#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/std/string/string.h>

namespace XXProject
{
    //! Per-entity inventory request interface. Handlers are bound to an
    //! EntityId; callers issue ``InventoryRequestBus::Event(target, &fn, ...)``.
    class InventoryRequests
        : public AZ::EBusTraits
    {
    public:
        // O3DE EBus convention: traits live on the *interface* (this class),
        // not on the derived bus alias — AZ::EBus<InventoryRequests> reads them
        // from InventoryRequests:: at template instantiation.
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        AZ_RTTI(InventoryRequests, "{A1B2C3D4-E5F6-7890-ABCD-EF1234567894}");

        virtual ~InventoryRequests() = default;

        //! Add an item to the inventory by its item entity ID. Returns true if successful.
        virtual bool AddItem(AZ::EntityId itemId) = 0;

        //! Remove an item from the inventory by its item entity ID. Returns true if successful.
        virtual bool RemoveItem(AZ::EntityId itemId) = 0;

        //! Get the count of a specific item type (by item entity ID) in the inventory.
        virtual int GetItemCount(AZ::EntityId itemId) const = 0;

        //! Get the current number of occupied slots in the inventory.
        virtual int GetOccupiedSlots() const = 0;

        //! Get the maximum number of slots in the inventory.
        virtual int GetCapacity() const = 0;

        //! Set the maximum number of slots in the inventory.
        virtual void SetCapacity(int capacity) = 0;

        //! Check if the inventory has room for an item (by item entity ID).
        virtual bool HasRoomFor(AZ::EntityId itemId) const = 0;

        //! Check if the inventory contains a specific item (by item entity ID).
        virtual bool ContainsItem(AZ::EntityId itemId) const = 0;

        //! Get all item entity IDs currently in the inventory.
        virtual AZStd::vector<AZ::EntityId> GetAllItems() const = 0;
    };

    using InventoryRequestBus = AZ::EBus<InventoryRequests>;

    //! Per-entity inventory notification interface. Listeners bind to a target
    //! EntityId and receive events as that entity's inventory state changes.
    class InventoryNotifications
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        AZ_RTTI(InventoryNotifications, "{B2C3D4E5-F6A7-8901-ABCD-EF1234567895}");

        virtual ~InventoryNotifications() = default;

        //! Fired when an item is added to the inventory.
        virtual void OnItemAdded(AZ::EntityId itemId) = 0;

        //! Fired when an item is removed from the inventory.
        virtual void OnItemRemoved(AZ::EntityId itemId) = 0;

        //! Fired when the inventory capacity changes.
        virtual void OnCapacityChanged(int newCapacity, int oldCapacity) = 0;

        //! Fired when the inventory becomes full.
        virtual void OnInventoryFull() = 0;

        //! Fired when the inventory is no longer full (has free slots).
        virtual void OnInventoryNoLongerFull() = 0;
    };

    using InventoryNotificationBus = AZ::EBus<InventoryNotifications>;
} // namespace XXProject
