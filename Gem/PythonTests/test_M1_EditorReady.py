#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Editor Test: M1.0 - Editor Ready

Validates that the XXProject Gem and its core components are loaded and functional.
This is a prerequisite for all other M1 tests.
"""
import sys
import azlmbr
import azlmbr.bus as bus
import azlmbr.editor as editor
import azlmbr.entity as entity

def test_core_components_registered():
    """Test that PlayerController, Stats, and Combat components can be created."""
    # Create a new entity
    entity_id = editor.ToolsApplicationRequestBus(bus.Broadcast, 'CreateNewEntity', entity.EntityId())
    assert entity_id.IsValid(), "Failed to create a new entity"
    
    # Define the component type IDs (to be updated by TechnicalDirectorAgent)
    # XXX: Replace these placeholders with actual TypeIds from xxproject_typeids.h
    player_controller_type_id = azlmbr.math.Uuid.CreateString('{PLACEHOLDER_PLAYER_CONTROLLER}')
    stats_type_id = azlmbr.math.Uuid.CreateString('{PLACEHOLDER_STATS}')
    combat_type_id = azlmbr.math.Uuid.CreateString('{PLACEHOLDER_COMBAT}')
    
    # Attempt to add each component
    added_player = editor.ComponentApplicationRequestsBus(bus.Broadcast, 'AddComponent', entity_id, player_controller_type_id)
    assert added_player, f"Failed to add PlayerControllerComponent (type: {player_controller_type_id})"
    
    added_stats = editor.ComponentApplicationRequestsBus(bus.Broadcast, 'AddComponent', entity_id, stats_type_id)
    assert added_stats, f"Failed to add StatsComponent (type: {stats_type_id})"
    
    added_combat = editor.ComponentApplicationRequestsBus(bus.Broadcast, 'AddComponent', entity_id, combat_type_id)
    assert added_combat, f"Failed to add CombatComponent (type: {combat_type_id})"
    
    # Clean up the entity (optional but good practice)
    editor.ToolsApplicationRequestBus(bus.Broadcast, 'DeleteEntity', entity_id)
    print("test_core_components_registered PASSED")

# Export the test function for the editor_test runner
__all__ = ['test_core_components_registered']
