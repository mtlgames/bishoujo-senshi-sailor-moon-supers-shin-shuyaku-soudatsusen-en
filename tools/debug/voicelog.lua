-- Logs each voice line the game starts: "VOICE HIRO bank 9 group 0 line 4 state d frame 1046". Use after warp.lua:
--   emu.py GAME.cue --out DIR --debugger --script tools/debug/warp.lua --script tools/debug/voicelog.lua --var "SCENE='win_mo_mc'" --var STAY=1
-- The addresses are the call of SsSepPlay inside play(), which both overlays carry a copy of (docs/re/voice.md).
local mem = PCSX.getMemPtr()
local function half(a) a = a % 0x200000; return mem[a] + 256 * mem[a + 1] end
for name, v in pairs({ HIRO = { 0x8006685C, 0x8006D778, 0x8008867C }, ENDI = { 0x8006636C, 0x8006C0D4, 0x800717A0 } }) do
  L.on_exec(v[1], function()
    -- the same address holds other code in other overlays: a play() call has the line in a1 and 1 in a2
    local r = PCSX.getRegisters().GPR.n
    if r.a2 == 1 and tonumber(r.a1) < 32 then
      L.log(string.format("VOICE %s bank %d group %d line %d state %x frame %d", name, half(v[2]), half(v[2] + 2), tonumber(r.a1), half(v[3]), L.frame))
    end
  end)
end
