-- Hello2.lua
-- Prints '[V10_M3_PROOF]' when the script component activates.
-- Manual fix-up: original LLM output (commit ca0bce6) defined the
-- OnActivate method on a never-declared Hello2 table -> nil ref at
-- runtime. Added the local-table declaration that the (subsequently
-- updated) script_writer prompt now mandates.
local Hello2 = {
    Properties = {},
}

function Hello2:OnActivate()
    Debug.Log("[V10_M3_PROOF]")
end

return Hello2
