-- Fight cheat for the agent playtesters (docs/playtester-brief.md), for play.py: --script tools/debug/play.lua --var "OUTCOME='win'"
-- A step that spends AFTER frames in one round decides the round: win, lose (1P's side) or draw (double KO). Shorter steps are
-- plain play; 1P only can't die in them when winning. play.py loads this anew on every step, so the count starts at 0 each time.
local ram = PCSX.getMemPtr()
local function half(a) a = a % 0x200000; return ram[a] + 256 * ram[a + 1] end
local function poke16(a, v) a = a % 0x200000; ram[a] = v % 256; ram[a + 1] = math.floor(v / 256) end
local PHASE, LIFE1, LIFE2 = 0x800989E4, 0x80093210, 0x80093212      -- docs/re/debug.md
local AFTER = 240
local fought = 0

-- the addresses are GAME's; other overlays keep other things there, so look for a piece of its code first
local function in_fight()
  return half(0x800621FC) == 0x0002 and half(0x800621FE) == 0x3402 and half(0x80062200) == 0x8006 and half(PHASE) == 1
end

L.on_frame(function()
  if not in_fight() then fought = 0; return end
  fought = fought + 1
  if OUTCOME == "win" then poke16(LIFE1, 1000) end
  if fought < AFTER then return end
  if OUTCOME ~= "lose" then poke16(LIFE2, 0) end
  if OUTCOME ~= "win" then poke16(LIFE1, 0) end
end)
