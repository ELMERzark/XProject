# Gem/PythonTests/Items/test_EquipmentComponent.py
import pytest
from unittest.mock import MagicMock, patch, PropertyMock
import azlmbr.math as math
import azlmbr.entity as entity
from azlmbr.bus import Bus, Event, Notification

class MockEquipmentRequests:
    def __init__(self):
        self.slots = {"Weapon": None, "Armor": None, "Accessory": None}
        self.notifications = []

    def EquipItem(self, itemId, slotName):
        if slotName not in self.slots:
            return False
        if self.slots[slotName] is not None:
            return False
        self.slots[slotName] = itemId
        return True

    def UnequipItem(self, slotName):
        if slotName not in self.slots:
            return False
        if self.slots[slotName] is None:
            return False
        self.slots[slotName] = None
        return True

    def GetEquippedItem(self, slotName):
        if slotName not in self.slots:
            return entity.EntityId()
        return self.slots[slotName] if self.slots[slotName] is not None else entity.EntityId()

    def GetEquippedItems(self):
        result = []
        for slot, item_id in self.slots.items():
            if item_id is not None:
                result.append((slot, item_id))
        return result

    def IsSlotOccupied(self, slotName):
        if slotName not in self.slots:
            return False
        return self.slots[slotName] is not None

    def GetSlotNames(self):
        return list(self.slots.keys())

    def GetEquippedCount(self):
        count = 0
        for item_id in self.slots.values():
            if item_id is not None:
                count += 1
        return count


@pytest.fixture
def equipment_component():
    """Fixture to create a mock EquipmentComponent with its EBus handler."""
    comp = MockEquipmentRequests()
    return comp


class TestEquipmentComponentEquip:
    """Tests for EquipItem functionality."""

    def test_equip_item_success(self, equipment_component):
        # arrange
        item_id = entity.EntityId()
        slot = "Weapon"
        # act
        result = equipment_component.EquipItem(item_id, slot)
        # assert
        assert result == True
        assert equipment_component.IsSlotOccupied(slot) == True
        assert equipment_component.GetEquippedItem(slot) == item_id

    def test_equip_item_invalid_slot_returns_false(self, equipment_component):
        # arrange
        item_id = entity.EntityId()
        slot = "InvalidSlot"
        # act
        result = equipment_component.EquipItem(item_id, slot)
        # assert
        assert result == False

    def test_equip_item_occupied_slot_returns_false(self, equipment_component):
        # arrange
        item1 = entity.EntityId()
        item2 = entity.EntityId()
        slot = "Weapon"
        equipment_component.EquipItem(item1, slot)
        # act
        result = equipment_component.EquipItem(item2, slot)
        # assert
        assert result == False
        assert equipment_component.GetEquippedItem(slot) == item1

    def test_equip_item_increases_equipped_count(self, equipment_component):
        # arrange
        item_id = entity.EntityId()
        initial_count = equipment_component.GetEquippedCount()
        # act
        equipment_component.EquipItem(item_id, "Weapon")
        # assert
        assert equipment_component.GetEquippedCount() == initial_count + 1


class TestEquipmentComponentUnequip:
    """Tests for UnequipItem functionality."""

    def test_unequip_item_success(self, equipment_component):
        # arrange
        item_id = entity.EntityId()
        slot = "Weapon"
        equipment_component.EquipItem(item_id, slot)
        # act
        result = equipment_component.UnequipItem(slot)
        # assert
        assert result == True
        assert equipment_component.IsSlotOccupied(slot) == False

    def test_unequip_item_empty_slot_returns_false(self, equipment_component):
        # arrange
        slot = "Weapon"
        # act
        result = equipment_component.UnequipItem(slot)
        # assert
        assert result == False

    def test_unequip_item_invalid_slot_returns_false(self, equipment_component):
        # arrange
        slot = "InvalidSlot"
        # act
        result = equipment_component.UnequipItem(slot)
        # assert
        assert result == False

    def test_unequip_item_decreases_equipped_count(self, equipment_component):
        # arrange
        item_id = entity.EntityId()
        slot = "Weapon"
        equipment_component.EquipItem(item_id, slot)
        initial_count = equipment_component.GetEquippedCount()
        # act
        equipment_component.UnequipItem(slot)
        # assert
        assert equipment_component.GetEquippedCount() == initial_count - 1


class TestEquipmentComponentQuery:
    """Tests for query methods."""

    def test_get_equipped_item_empty_slot(self, equipment_component):
        # act
        item_id = equipment_component.GetEquippedItem("Weapon")
        # assert
        assert item_id.IsValid() == False

    def test_get_equipped_item_occupied_slot(self, equipment_component):
        # arrange
        item_id = entity.EntityId()
        slot = "Weapon"
        equipment_component.EquipItem(item_id, slot)
        # act
        result = equipment_component.GetEquippedItem(slot)
        # assert
        assert result == item_id

    def test_get_equipped_items_empty(self, equipment_component):
        # act
        items = equipment_component.GetEquippedItems()
        # assert
        assert items == []

    def test_get_equipped_items_with_items(self, equipment_component):
        # arrange
        weapon = entity.EntityId()
        armor = entity.EntityId()
        equipment_component.EquipItem(weapon, "Weapon")
        equipment_component.EquipItem(armor, "Armor")
        # act
        items = equipment_component.GetEquippedItems()
        # assert
        assert len(items) == 2
        assert ("Weapon", weapon) in items
        assert ("Armor", armor) in items

    def test_is_slot_occupied_empty(self, equipment_component):
        # act
        result = equipment_component.IsSlotOccupied("Weapon")
        # assert
        assert result == False

    def test_is_slot_occupied_after_equip(self, equipment_component):
        # arrange
        item_id = entity.EntityId()
        equipment_component.EquipItem(item_id, "Weapon")
        # act
        result = equipment_component.IsSlotOccupied("Weapon")
        # assert
        assert result == True

    def test_get_slot_names(self, equipment_component):
        # act
        slots = equipment_component.GetSlotNames()
        # assert
        assert "Weapon" in slots
        assert "Armor" in slots
        assert "Accessory" in slots
        assert len(slots) == 3

    def test_get_equipped_count_zero(self, equipment_component):
        # act
        count = equipment_component.GetEquippedCount()
        # assert
        assert count == 0

    def test_get_equipped_count_after_equip(self, equipment_component):
        # arrange
        item_id = entity.EntityId()
        equipment_component.EquipItem(item_id, "Weapon")
        # act
        count = equipment_component.GetEquippedCount()
        # assert
        assert count == 1

    def test_get_equipped_item_invalid_slot(self, equipment_component):
        # act
        item_id = equipment_component.GetEquippedItem("InvalidSlot")
        # assert
        assert item_id.IsValid() == False
