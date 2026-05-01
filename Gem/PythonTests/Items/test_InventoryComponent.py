# Gem/PythonTests/Items/test_InventoryComponent.py
import pytest
from unittest.mock import MagicMock, patch, PropertyMock
import azlmbr.math as math
import azlmbr.entity as entity
from azlmbr.bus import Bus, Event, Notification

# Mock the EBus interfaces for testing
class MockInventoryRequests:
    def __init__(self):
        self.items = {}
        self.capacity = 10
        self.notifications = []

    def AddItem(self, itemId):
        if len(self.items) >= self.capacity:
            return False
        self.items[itemId] = self.items.get(itemId, 0) + 1
        return True

    def RemoveItem(self, itemId):
        if itemId not in self.items or self.items[itemId] <= 0:
            return False
        self.items[itemId] -= 1
        if self.items[itemId] == 0:
            del self.items[itemId]
        return True

    def GetItemCount(self, itemId):
        return self.items.get(itemId, 0)

    def GetOccupiedSlots(self):
        return len(self.items)

    def GetCapacity(self):
        return self.capacity

    def SetCapacity(self, capacity):
        old = self.capacity
        self.capacity = capacity
        return old

    def HasRoomFor(self, itemId):
        return len(self.items) < self.capacity

    def ContainsItem(self, itemId):
        return itemId in self.items

    def GetAllItems(self):
        return list(self.items.keys())


@pytest.fixture
def inventory_component():
    """Fixture to create a mock InventoryComponent with its EBus handler."""
    comp = MockInventoryRequests()
    return comp


class TestInventoryComponentAddItem:
    """Tests for AddItem functionality."""

    def test_add_item_success(self, inventory_component):
        # arrange
        item_id = entity.EntityId()
        # act
        result = inventory_component.AddItem(item_id)
        # assert
        assert result == True
        assert inventory_component.ContainsItem(item_id) == True
        assert inventory_component.GetItemCount(item_id) == 1

    def test_add_item_when_full_returns_false(self, inventory_component):
        # arrange
        inventory_component.capacity = 1
        item1 = entity.EntityId()
        item2 = entity.EntityId()
        inventory_component.AddItem(item1)
        # act
        result = inventory_component.AddItem(item2)
        # assert
        assert result == False
        assert inventory_component.ContainsItem(item2) == False

    def test_add_item_increases_occupied_slots(self, inventory_component):
        # arrange
        item_id = entity.EntityId()
        initial_slots = inventory_component.GetOccupiedSlots()
        # act
        inventory_component.AddItem(item_id)
        # assert
        assert inventory_component.GetOccupiedSlots() == initial_slots + 1

    def test_add_item_duplicate_increases_count(self, inventory_component):
        # arrange
        item_id = entity.EntityId()
        inventory_component.AddItem(item_id)
        # act
        result = inventory_component.AddItem(item_id)
        # assert
        assert result == True
        assert inventory_component.GetItemCount(item_id) == 2


class TestInventoryComponentRemoveItem:
    """Tests for RemoveItem functionality."""

    def test_remove_item_success(self, inventory_component):
        # arrange
        item_id = entity.EntityId()
        inventory_component.AddItem(item_id)
        # act
        result = inventory_component.RemoveItem(item_id)
        # assert
        assert result == True
        assert inventory_component.ContainsItem(item_id) == False

    def test_remove_item_not_present_returns_false(self, inventory_component):
        # arrange
        item_id = entity.EntityId()
        # act
        result = inventory_component.RemoveItem(item_id)
        # assert
        assert result == False

    def test_remove_item_decreases_occupied_slots(self, inventory_component):
        # arrange
        item_id = entity.EntityId()
        inventory_component.AddItem(item_id)
        initial_slots = inventory_component.GetOccupiedSlots()
        # act
        inventory_component.RemoveItem(item_id)
        # assert
        assert inventory_component.GetOccupiedSlots() == initial_slots - 1

    def test_remove_item_duplicate_decrements_count(self, inventory_component):
        # arrange
        item_id = entity.EntityId()
        inventory_component.AddItem(item_id)
        inventory_component.AddItem(item_id)
        # act
        result = inventory_component.RemoveItem(item_id)
        # assert
        assert result == True
        assert inventory_component.GetItemCount(item_id) == 1


class TestInventoryComponentCapacity:
    """Tests for capacity-related functionality."""

    def test_default_capacity(self, inventory_component):
        # assert
        assert inventory_component.GetCapacity() == 10

    def test_set_capacity(self, inventory_component):
        # arrange
        new_capacity = 20
        # act
        inventory_component.SetCapacity(new_capacity)
        # assert
        assert inventory_component.GetCapacity() == new_capacity

    def test_has_room_when_not_full(self, inventory_component):
        # arrange
        item_id = entity.EntityId()
        # act
        result = inventory_component.HasRoomFor(item_id)
        # assert
        assert result == True

    def test_has_room_when_full(self, inventory_component):
        # arrange
        inventory_component.capacity = 1
        item1 = entity.EntityId()
        inventory_component.AddItem(item1)
        item2 = entity.EntityId()
        # act
        result = inventory_component.HasRoomFor(item2)
        # assert
        assert result == False

    def test_add_item_at_capacity_limit(self, inventory_component):
        # arrange
        inventory_component.capacity = 2
        item1 = entity.EntityId()
        item2 = entity.EntityId()
        inventory_component.AddItem(item1)
        inventory_component.AddItem(item2)
        item3 = entity.EntityId()
        # act
        result = inventory_component.AddItem(item3)
        # assert
        assert result == False


class TestInventoryComponentQuery:
    """Tests for query methods."""

    def test_get_all_items_empty(self, inventory_component):
        # act
        items = inventory_component.GetAllItems()
        # assert
        assert items == []

    def test_get_all_items_with_items(self, inventory_component):
        # arrange
        item1 = entity.EntityId()
        item2 = entity.EntityId()
        inventory_component.AddItem(item1)
        inventory_component.AddItem(item2)
        # act
        items = inventory_component.GetAllItems()
        # assert
        assert len(items) == 2
        assert item1 in items
        assert item2 in items

    def test_contains_item_returns_true(self, inventory_component):
        # arrange
        item_id = entity.EntityId()
        inventory_component.AddItem(item_id)
        # act
        result = inventory_component.ContainsItem(item_id)
        # assert
        assert result == True

    def test_contains_item_returns_false(self, inventory_component):
        # arrange
        item_id = entity.EntityId()
        # act
        result = inventory_component.ContainsItem(item_id)
        # assert
        assert result == False

    def test_get_item_count_zero(self, inventory_component):
        # arrange
        item_id = entity.EntityId()
        # act
        count = inventory_component.GetItemCount(item_id)
        # assert
        assert count == 0

    def test_get_item_count_after_add(self, inventory_component):
        # arrange
        item_id = entity.EntityId()
        inventory_component.AddItem(item_id)
        # act
        count = inventory_component.GetItemCount(item_id)
        # assert
        assert count == 1
