-- The QA tour's half inside the emulator (tools/tour.py), after warp.lua with STAY=1:
--   LINE <id> frame n     the game starts a voice line (id as in script/voice.tsv); LATER frames on it takes l<frame>_<id>.png
--   DRAW <text>           our engine draws this piece of text (TEXT_HIRO, TEXT_ENDI: where text() in patch/subs.c is; build only)
-- VARIANT=0/1 picks which of a fighter's two won / lost lines ENDI plays; QUIET=n stops n frames after the last voice line.
local mem = PCSX.getMemPtr()
local function half(a) a = a % 0x200000; return mem[a] + 256 * mem[a + 1] end
local BANKS = { HIRO = { [0] = "02", "03", "091", "092", "093", "094", "095", "096", "101", "102", "103", "104", "105", "106" },
                ENDI = { [0] = "111", "112", "113", "114", "115", "116", "07", "08", "05" } }
local due, last = {}, nil

-- play()'s call of SsSepPlay and the bank and group it was asked for, as in voicelog.lua
for name, v in pairs({ HIRO = { 0x8006685C, 0x8006D778 }, ENDI = { 0x8006636C, 0x8006C0D4 } }) do
  L.on_exec(v[1], function()
    if OVERLAY ~= name then return end
    local id = string.format("%s_%d_%02d", BANKS[name][half(v[2])] or "?", half(v[2] + 2), tonumber(PCSX.getRegisters().GPR.n.a1))
    L.log("LINE " .. id .. " frame " .. L.frame)
    due[L.frame + (LATER or 50)] = id
    last = L.frame
  end)
end

for name, address in pairs({ HIRO = TEXT_HIRO, ENDI = TEXT_ENDI }) do
  L.on_exec(address, function()
    if OVERLAY ~= name then return end
    local r = PCSX.getRegisters().GPR.n
    local s, a = {}, tonumber(r.a2) % 0x200000
    for i = 1, tonumber(r.a3) do s[i] = string.char(mem[a + i - 1]) end
    L.log("DRAW " .. table.concat(s))
  end)
end

-- PLAY=1: 1P goes through its normal, special and super moves (Easy Auto: L / R + a button), nobody loses life, no time runs out
local B = PCSX.CONSTS.PAD.BUTTON
local MOVES = { { "RIGHT" }, { "L1", "SQUARE" }, { "TRIANGLE" }, { "R1", "SQUARE" }, { "RIGHT" }, { "L2", "SQUARE" }, { "CIRCLE" }, { "R2", "TRIANGLE" },
                { "UP", "RIGHT" }, { "CROSS" }, { "L1", "TRIANGLE" }, { "DOWN", "CIRCLE" }, { "R1", "CIRCLE" }, { "LEFT" }, { "L2", "TRIANGLE" },
                { "SQUARE" } }
local function mash(n)
  local pad, k = PCSX.SIO0.slots[1].pads[1], math.floor(n / 45)
  local move, t = MOVES[k % #MOVES + 1], n % 45
  for i, key in ipairs(move) do
    if t == 4 * i then pad.setOverride(B[key]) elseif t == 30 then pad.clearOverride(B[key]) end
  end
  for _, a in ipairs({ 0x93210, 0x93212 }) do mem[a], mem[a + 1] = 0xE8, 3 end
  for i, v in ipairs({ 0x30, 0x1B, 0x0F, 0 }) do mem[0x9309C + i - 1] = v end      -- 990000: 99 seconds
  if AUTO then mem[0x58CE8], mem[0x58CF0] = AUTO % 2, math.floor(AUTO / 2) end
end

L.on_frame(function(n)
  if PLAY and OVERLAY == "GAME" and half(0x989E4) == 1 then mash(n) end
  if VARIANT and OVERLAY == "ENDI" then mem[0x6E15C] = VARIANT end
  if due[n] then L.shot(string.format("l%06d_%s.png", n, due[n])) end
  if QUIET and last and n > last + QUIET then L.stop() end
end)
