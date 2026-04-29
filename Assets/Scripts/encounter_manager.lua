-- M1 Encounter Manager Script
-- 
-- Responsibilities:
-- 1. Listens for LevelFlowEvents.OnLevelStart
-- 2. Locates the enemy entity named "EnemyCube"
-- 3. Listens for CombatComponent's OnEnemyDefeated event (via LevelFlowEvents)
-- 4. When enemy dies, logs success and resets encounter (optional)

local EncounterManager = {
    properties = {
        EnemyName = { default = "EnemyCube", description = "Name of the initial enemy entity" },
        PlayerName = { default = "PlayerCube", description = "Name of the player entity" }
    },
    enemyEntityId = EntityId()
}

function EncounterManager:OnActivate()
    -- Subscribe to LevelFlowEvents
    self.levelFlowHandler = LevelFlowEvents.Connect(self, self.entityId)
    Debug.Log("[EncounterManager] Activated and listening for LevelFlowEvents.")
end

function EncounterManager:OnDeactivate()
    if self.levelFlowHandler then
        self.levelFlowHandler:Disconnect()
        self.levelFlowHandler = nil
    end
    Debug.Log("[EncounterManager] Deactivated.")
end

-- Event handlers

function EncounterManager:OnLevelStart(levelId)
    Debug.Log("[EncounterManager] Level started! Attempting to find enemy: " .. self.properties.EnemyName)

    -- Find enemy entity by name
    self.enemyEntityId = EntityManagerRequestBus.Broadcast.FindEntityByName(self.properties.EnemyName)
    if self.enemyEntityId:IsValid() then
        Debug.Log("[EncounterManager] Found enemy entity: " .. self.enemyEntityId:ToString())
        -- Reserve: Subscribe to enemy death event via EBus
        -- Example: self.enemyDeathHandler = CombatEventBus.Connect(self, self.enemyEntityId)
    else
        Debug.Log("[EncounterManager] WARNING: Could not find enemy entity named: " .. self.properties.EnemyName)
    end
end

function EncounterManager:OnEnemyDefeated(enemyId)
    Debug.Log("[EncounterManager] Enemy defeated! Entity ID: " .. enemyId:ToString())

    -- Option 1: Simple log (M1)
    -- Option 2: Destroy the enemy entity after a delay
    -- Example: EntityManagerRequestBus.Broadcast.DeleteEntityById(enemyId)

    -- Clear reference
    self.enemyEntityId = EntityId()

    -- Optional: Reset or trigger next wave
    -- For M1, we just end. Log victory.
    Debug.Log("[EncounterManager] VICTORY! Level complete (placeholder).")
end

return EncounterManager