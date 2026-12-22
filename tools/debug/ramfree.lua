-- Is the RAM behind HIRO and ENDI unused? On the original disc: fills it with 0x5A as the overlay starts and counts what
-- the game changed there by the time the next overlay is started, and at the end of the run. After warp.lua:
--   emu.py ORIGINAL.cue --out DIR --debugger --script tools/debug/warp.lua --script tools/debug/ramfree.lua --var "SCENE='continue_yes'" --var STAY=1
local mem = PCSX.getMemPtr()
local AREA = { [5] = { 0x88744, 0xD9F00 }, [10] = { 0x718E0, 0x13E500 } }   -- HIRO, ENDI: from the end of the file to its first buffer
local overlay, area
local function report(when)
  if not area then return end
  local n, first, last = 0, nil, nil
  for a = area[1], area[2] - 1 do
    if mem[a] ~= 0x5A then n = n + 1; first = first or a; last = a end
  end
  L.log(string.format("RAMFREE overlay %d %s: %d bytes changed %x-%x", overlay, when, n, first or 0, last or 0))
end
L.on_exec(0x800112D4, function()
  report("left"); area = nil
  overlay = tonumber(PCSX.getRegisters().GPR.n.a0)
end)
L.on_exec(0x80011340, function()        -- run_overlay's jalr: the file is loaded, its entry point is next
  area = AREA[overlay]
  if area then for a = area[1], area[2] - 1 do mem[a] = 0x5A end end
end)
L.on_frame(function(n) if RAMFREE_AT and n == RAMFREE_AT then report("frame " .. n) end end)
