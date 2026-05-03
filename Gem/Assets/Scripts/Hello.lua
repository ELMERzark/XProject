-- V10.1 M1 — first .lua in this project. Goal: prove the Lua scripting
-- pipeline is wired (AssetProcessor scans the file, Editor recognizes
-- the asset, Lua Script component accepts it as a Script Asset).
--
-- Minimal Lua Script Component: defines OnActivate / OnDeactivate, prints
-- to the editor / runtime log so a PlayMode smoke (V10.3) can verify
-- by grepping for the marker string.

local Hello = {
    Properties = {
        message = {
            default = "Hello from V10.1 M1 script_writer pipeline",
            description = "Text to print on activation; PlayMode smoke greps for this.",
        },
    },
}

function Hello:OnActivate()
    Debug.Log("[V10_M1_HELLO_ACTIVATE] " .. tostring(self.Properties.message))
end

function Hello:OnDeactivate()
    Debug.Log("[V10_M1_HELLO_DEACTIVATE]")
end

return Hello
