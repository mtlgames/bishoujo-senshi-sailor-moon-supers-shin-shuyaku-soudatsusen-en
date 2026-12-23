-- Debug warp: from a cold boot, replace the first overlay the main loop starts (TITL) with any other, with the story
-- globals set, and return into the main loop where that overlay normally returns. The game then runs on by itself.
--   emu.py GAME.cue --out DIR --debugger --script tools/debug/warp.lua --var "SCENE='report_luna'" --frames 9000 --sheet
--   --var GOD=1 keeps 1P's life full, --var TRACE=1 logs every state change, --var STAY=1 runs on after the scene is reached
-- scene_states.py passes SCENE_FLAG/SCENE_VAL: SCENE_OK needs that byte to match AND the scene's own stop condition to
-- have been met, so a state number shared by two overlays can't pass for the other. Addresses: docs/re/debug.md.
local ram = PCSX.getMemPtr()
local function peek(a) return ram[a % 0x200000] end
local function peek16(a) return peek(a) + 256 * peek(a + 1) end
local function poke16(a, v) v = v % 65536; ram[a % 0x200000] = v % 256; ram[a % 0x200000 + 1] = math.floor(v / 256) end
local function regs() return PCSX.getRegisters().GPR.n end

local RUN_OVERLAY, RESULT, MODE, VS_COM = 0x800112D4, 0x8005E400, 0x8005CA4C, 0x80058CEE
local P1, P2, LEFT, WINNER, SPEAKER = 0x80058CE4, 0x80058CE6, 0x80058CB4, 0x8005E448, 0x80059F3C
local CHAMPION = 0x80059E5C   -- who won the story last: the title screen's picture
local PHASE, LIFE1, LIFE2, TIME = 0x800989E4, 0x80093210, 0x80093212, 0x8009309C   -- GAME; phase 1 = fighting
local GAME, LOAD, TITL, HIRO, VS2P, VSCO, TRAN, OPTI, ENDI = 0, 3, 4, 5, 6, 7, 8, 9, 10
local NAMES = { [0] = "GAME", "TITLE", "SOUND", "LOAD", "TITL", "HIRO", "VS2P", "VSCO", "TRAN", "OPTI", "ENDI" }
-- the screen each overlay is on (bit 15 = being set up)
local STATE = { [GAME] = 0x80097968, [TITL] = 0x80076094, [HIRO] = 0x8008867C, [VS2P] = 0x80087964, [VSCO] = 0x80087404,
                [TRAN] = 0x80082464, [OPTI] = 0x8006FE48, [ENDI] = 0x800717A0 }
-- where the main loop goes on after each overlay
local BACK = { [HIRO] = 0x80010FFC, [LOAD] = 0x80011018, [ENDI] = 0x80011028, [VS2P] = 0x8001107C, [VSCO] = 0x8001107C,
               [TRAN] = 0x800110CC, [OPTI] = 0x80010F84, [TITL] = 0x80010F8C }
-- fighter id -> its value in the list of opponents still to beat (-1 = beaten)
local LISTED = { [0] = 4, 6, 3, 2, 7, 5, 1, 9, 8, 0 }

local scene
if SCENE and SCENE ~= "" then
  scene = dofile(ROOT .. "tools/debug/scenes.lua")[SCENE] or error("warp.lua: no scene " .. tostring(SCENE))
end
local current, part, starts, round, fighting = nil, 0, 0, 0, false

-- `beaten` opponents down (0-9), p2 next: slots 0-5 are the Inner Senshi, 6-9 the Outer ones
local function story(s)
  local list = {}
  if s.beaten < 5 then
    list[1] = LISTED[s.p2]
    for id = 0, 5 do if id ~= s.p1 and id ~= s.p2 and #list < 5 - s.beaten then list[#list + 1] = LISTED[id] end end
  end
  for i = 0, 5 do poke16(LEFT + 2 * i, list[i + 1] or -1) end
  for i, id in ipairs({ 6, 7, 9, 8 }) do poke16(LEFT + 10 + 2 * i, i + 5 <= s.beaten and -1 or LISTED[id]) end
end

L.on_exec(RUN_OVERLAY, function()
  local r = regs()
  starts = starts + 1
  if starts == 1 and scene then
    poke16(MODE, scene.mode or 0); poke16(RESULT, scene.result or 1); poke16(RESULT + 2, 0)
    poke16(VS_COM, scene.vscom or 0)
    if scene.p1 then poke16(P1, scene.p1) end
    if scene.p2 then poke16(P2, scene.p2) end
    if scene.beaten then story(scene) end
    if scene.winner then poke16(WINNER, scene.winner) end
    if scene.speaker then poke16(SPEAKER, scene.speaker) end
    if scene.champion then poke16(CHAMPION, scene.champion) end
    r.a0, r.ra = scene.ov, BACK[scene.ov]
    L.log("WARP " .. SCENE .. " frame " .. L.frame)
  end
  current, part = tonumber(r.a0), 0
  OVERLAY = NAMES[current]      -- for the scripts after this one (tour.lua)
  L.log(string.format("OVERLAY %s frame %d", NAMES[current] or current, L.frame))
end)

-- ENDI's screen number stays the same through its movies and the credits: 0x100 = a movie, 0x200 = the credits
for pc, mark in pairs({ [0x80065D0C] = 0x100, [0x800673DC] = 0x200 }) do
  L.on_exec(pc, function() if current == ENDI then part = mark end end)
end

-- Only one controller is connected: VS2P gets 1P's buttons for 2P too, just before it reads the two pad buffers
L.on_exec(0x80064384, function()
  if current == VS2P then for i = 0, 3 do ram[0x879B8 + i] = ram[0x87990 + i] end end
end)

-- HIRO draws the next opponent at random: v0 = the fighter id it is about to store in P2
L.on_exec(0x8006858C, function()
  if current == HIRO and scene and scene.p2 then regs().v0 = scene.p2 end
end)

-- Report-card viewer (scene.cards): draw_line(string, x, y) gets line 1-3 of comment `card` instead of the one the
-- fight's statistics picked, and every CARD_FRAMES the card is set up again with the next comment. One shot each.
local LINES, CARD_FRAMES, card, drawn = 0x8006BD00, 90, 0, 0
L.on_exec(0x80067998, function()
  if current ~= ENDI or not (scene and scene.cards) then return end
  local r = regs()
  local line = r.a1 == 0x200 and 1 or r.a2 == 0xF0 and 0 or 2
  local p = LINES + 4 * ((scene.speaker * 9 + card) * 3 + line)
  r.a0 = peek16(p) + 65536 * peek16(p + 2)
  if line == 2 then drawn = L.frame; L.log(string.format("CARD %d %d frame %d", scene.speaker, card, L.frame)) end
end)
local function next_card(n)
  if drawn == 0 then return end
  if n == drawn + CARD_FRAMES - 10 then L.shot(string.format("card_%d_%d.png", scene.speaker, card)) end
  if n == drawn + CARD_FRAMES and card < 8 then card, drawn = card + 1, 0; poke16(STATE[ENDI], peek16(STATE[ENDI]) + 0x8000) end
end

-- scene.press[state] = "circle,down": pressed in turn on both pads while the overlay `at` shows that state; a list
-- that ends in "-" is pressed once per visit.
local B = PCSX.CONSTS.PAD.BUTTON
local KEYS = { circle = B.CIRCLE, cross = B.CROSS, start = B.START, up = B.UP, down = B.DOWN, left = B.LEFT, right = B.RIGHT }
local held, turn, since = nil, 0, 0
local function pads(name)
  if held == name then return end
  for slot = 1, 2 do
    local pad = PCSX.SIO0.slots[slot].pads[1]
    if held then pad.clearOverride(KEYS[held]) end
    if name then pad.setOverride(KEYS[name]) end
  end
  held = name
end
local function press(list, n)
  if not list then pads(nil); return end
  local t = (n - since) % 48
  if t == 24 then
    local keys = {}
    for k in list:gmatch("[^,]+") do keys[#keys + 1] = k end
    turn = turn + 1
    local k = keys[#keys] == "-" and keys[math.min(turn, #keys)] or keys[(turn - 1) % #keys + 1]
    pads(k ~= "-" and k or nil)
  elseif t == 30 then pads(nil) end
end

-- scene.rounds, one letter a round: 1 / 2 = 1P / 2P wins by KO, k = double KO, t = time up with 1P ahead, d = time up, even
local function fight(n, started)
  local how = scene and scene.rounds and scene.rounds:sub(round, round)
  if n < started + 60 or not how then return end
  if how == "1" or how == "k" then poke16(LIFE2, 0) end
  if how == "2" or how == "k" then poke16(LIFE1, 0) end
  if how == "t" or how == "d" then poke16(TIME, 0); poke16(TIME + 2, 0) end
  if how == "t" then poke16(LIFE2, 1) end
  if how == "d" then poke16(LIFE2, peek16(LIFE1)) end
end

local seen, last, started, met, reached = nil, nil, 0, 0, false
L.on_frame(function(n)
  if scene and scene.speaker and starts > 0 then poke16(SPEAKER, scene.speaker) end
  if scene and scene.cards then next_card(n) end
  local at = scene and (scene.at or scene.ov)
  local st = current and STATE[current] and peek16(STATE[current])
  if current == GAME then
    local phase = peek16(PHASE)
    if phase == 1 and not fighting then round = round + 1; started = n end
    fighting = phase == 1
    if fighting then fight(n, started); if GOD or scene and scene.god then poke16(LIFE1, 1000) end end
    st = round * 0x10000 + phase * 0x100 + st       -- round, phase, step of the phase
  end
  if current == ENDI then st = st + part end
  local where = current and (NAMES[current] .. string.format(" %x", st or 0))
  if where ~= seen then
    seen, since, turn, met = where, n, 0, n
    if TRACE then L.log("STATE " .. where .. " frame " .. n) end
  end
  if scene and scene.shots and current == at and n == met + 24 then L.shot(string.format("s%05x.png", st)) end
  if scene and current == at then
    if scene.every and n % scene.every == 0 then L.shot(string.format("f%06d_%x.png", n, st)) end
    if scene.go and st == scene.go[1] and n == met + 40 then poke16(STATE[at], scene.go[2] + 0x8000) end
  end
  press(scene and scene.press and current == at and scene.press[st], n)
  if scene and scene.stop and current == at and st == scene.stop[1] and n >= met + scene.stop[2] and not reached then
    reached = true
    if not STAY then L.stop() end
  end
  if scene and scene.cards and card == 8 and drawn > 0 and n > drawn + CARD_FRAMES then reached = true; if not STAY then L.stop() end end
  if SCENE_FLAG then
    local ok = peek(SCENE_FLAG) == SCENE_VAL and (reached or not scene)
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
