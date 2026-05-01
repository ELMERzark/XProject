#pragma once

#include <AzCore/EBus/EBus.h>
#include <AzCore/Component/EntityId.h>
#include <AzCore/std/string/string.h>
#include <AzCore/std/containers/vector.h>

namespace XXProject
{
    //! Per-entity equipment request interface. Handlers are bound to an
    //! EntityId; callers issue ``EquipmentRequestBus::Event(target, &fn, ...)``.
    class EquipmentRequests
        : public AZ::EBusTraits
    {
    public:
        // O3DE EBus convention: traits live on the *interface* (this class),
        // not on the derived bus alias — AZ::EBus<EquipmentRequests> reads them
        // from EquipmentRequests:: at template instantiation.
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        AZ_RTTI(EquipmentRequests, "{C1D2E3F4-A5B6-4789-9012-3456789ABCDE}");

        virtual ~EquipmentRequests() = default;

        //! Equip an item from the inventory (by item entity ID) into the specified slot.
        //! Returns true if successful, false if the item cannot be equipped.
        virtual bool EquipItem(AZ::EntityId itemId, const AZStd::string& slotName) = 0;

        //! Unequip the item currently in the specified slot and return it to the inventory.
        //! Returns true if successful, false if the slot is empty or unequip fails.
        virtual bool UnequipItem(const AZStd::string& slotName) = 0;

        //! Get the item entity ID currently equipped in the specified slot.
        //! Returns an invalid EntityId if the slot is empty.
        virtual AZ::EntityId GetEquippedItem(const AZStd::string& slotName) const = 0;

        //! Get all currently equipped item entity IDs, mapped by slot name.
        virtual AZStd::vector<AZStd::pair<AZStd::string, AZ::EntityId>> GetEquippedItems() const = 0;

        //! Check if a specific slot is currently occupied.
        virtual bool IsSlotOccupied(const AZStd::string& slotName) const = 0;

        //! Get the list of all valid slot names for this entity.
        virtual AZStd::vector<AZStd::string> GetSlotNames() const = 0;

        //! Get the number of equipped items.
        virtual int GetEquippedCount() const = 0;
    };

    using EquipmentRequestBus = AZ::EBus<EquipmentRequests>;

    //! Per-entity equipment notification interface. Listeners bind to a target
    //! EntityId and receive events as that entity's equipment state changes.
    class EquipmentNotifications
        : public AZ::EBusTraits
    {
    public:
        static const AZ::EBusAddressPolicy AddressPolicy = AZ::EBusAddressPolicy::ById;
        using BusIdType = AZ::EntityId;

        AZ_RTTI(EquipmentNotifications, "{D2E3F4A5-B6C7-8901-2345-6789ABCDEF01}");

        virtual ~EquipmentNotifications() = default;

        //! Fired when an item is equipped into a slot.
        virtual void OnItemEquipped(AZ::EntityId itemId, const AZStd::string& slotName) = 0;

        //! Fired when an item is unequipped from a slot.
        virtual void OnItemUnequipped(AZ::EntityId itemId, const AZStd::string& slotName) = 0;

        //! Fired when the equipment set changes (e.g., after multiple changes).
        virtual void OnEquipmentChanged() = 0;
    };

    using EquipmentNotificationBus = AZ::EBus<EquipmentNotifications>;
} // namespace XXProject
