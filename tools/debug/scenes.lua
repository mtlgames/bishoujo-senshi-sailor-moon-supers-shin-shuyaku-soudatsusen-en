-- The warps of warp.lua (docs/re/debug.md). Fields:
--   ov         overlay to start; at = the overlay the scene is in, if not ov
--   result, mode, vscom, p1, p2, winner, speaker, champion   globals; beaten = opponents beaten so far (0-9)
--   press      { [screen] = "circle,down" } pressed in turn on that screen; a list ending in "-" is pressed once
--   go         { from, to }: when screen `from` is up, open screen `to` directly
--   rounds     how each round ends: 1 / 2 = 1P / 2P by KO, k = double KO, t = time up with 1P ahead, d = time up, even
--   god        1P's life stays full
--   stop       { screen, frames }: reached after that many frames on the screen. GAME screens: round, phase, step (hex pairs)
--   shots      a picture of every screen on the way; every = a picture every so many frames
local GAME, LOAD, TITL, HIRO, VS2P, VSCO, TRAN, OPTI, ENDI = 0, 3, 4, 5, 6, 7, 8, 9, 10
local ID = { [0] = "mo", "mc", "mr", "jp", "vi", "ch", "pl", "np", "ur", "st" }
local SPEAKERS = { [0] = "tuxedo", "luna", "artemis" }
local OUTER = { [6] = 5, [7] = 6, [9] = 7, [8] = 8 }    -- fights won before each Outer Senshi comes up
local S = {}

for c = 0, 5 do S["title_" .. ID[c]] = { ov = TITL, result = 2, champion = c, stop = { 1, 60 } } end
S.opening_logo = { ov = TITL, result = 0, stop = { 0, 1700 } }

S.options = { ov = OPTI, stop = { 1, 60 } }
S.options_difficulty = { ov = OPTI, go = { 1, 0x64 }, stop = { 0x64, 60 } }
S.options_sound = { ov = OPTI, go = { 1, 0x6E }, stop = { 0x6E, 60 } }
S.options_controls = { ov = OPTI, go = { 1, 0x78 }, stop = { 0x78, 60 } }
S.options_autohelp = { ov = OPTI, go = { 1, 0x79 }, stop = { 0x79, 60 } }

-- the select screens of each mode, up to a given one
local done = "down,down,down,down,down,down,down,down,down,circle"
local function menu(base, press, stop)
  base.press, base.stop = press, stop
  return base
end
local function modes(name, base)
  S[name .. "_select"] = menu(base(), { [0] = "start" }, { 10, 60 })
  S[name .. "_auto"] = menu(base(), { [0] = "start", [10] = "circle", [2] = "circle" }, { 3, 40 })
  S[name .. "_ability"] = menu(base(), { [0] = "start", [10] = "circle", [2] = "circle", [3] = "circle" }, { 4, 90 })
end
modes("story", function() return { ov = HIRO, result = 0 } end)
modes("vs2p", function() return { ov = VS2P, mode = 1 } end)
modes("vscom", function() return { ov = VSCO, mode = 1, vscom = 1 } end)
for _, name in ipairs({ "vs2p", "vscom" }) do
  local base = name == "vs2p" and { ov = VS2P, mode = 1 } or { ov = VSCO, mode = 1, vscom = 1 }
  S[name .. "_stage"] = menu(base, { [0] = "start", [10] = "circle", [2] = "circle", [3] = "circle", [4] = done }, { 5, 50 })
end
S.practice_select = menu({ ov = TRAN, mode = 2 }, {}, { 10, 60 })
S.story_intro = { ov = HIRO, result = 0, stop = { 0, 1500 } }

for p = 0, 9 do
  S["moves_" .. ID[p]] = { ov = LOAD, at = GAME, mode = 2, p1 = p, p2 = (p + 1) % 10, speaker = 1,
                           press = { [0x10100] = "start,-" }, stop = { 0x10100, 120 } }
end
for s = 0, 2 do
  S["calls_" .. SPEAKERS[s]] = { ov = LOAD, at = GAME, mode = 1, p1 = 0, p2 = 1, speaker = s, rounds = "ddd1", shots = true,
                                 stop = { 0x40206, 10 } }
  for p = 0, 9 do
    S["winner_" .. SPEAKERS[s] .. "_" .. ID[p]] = { ov = LOAD, at = GAME, mode = 1, p1 = p, p2 = (p + 1) % 10, speaker = s,
                                                     rounds = "1", stop = { 0x10206, 10 } }
  end
  S["cards_" .. SPEAKERS[s]] = { ov = ENDI, p1 = 0, p2 = 1, beaten = 0, winner = 1, speaker = s, cards = true }
end
-- a card reached through a real fight: only then VRAM holds the fight's graphics where the card's text goes
S.card_after_fight = { ov = LOAD, at = ENDI, mode = 0, p1 = 0, p2 = 2, beaten = 0, speaker = 1, rounds = "11", stop = { 0x14, 240 } }
S.pause = { ov = LOAD, at = GAME, mode = 1, p1 = 0, p2 = 1, speaker = 1, press = { [0x10100] = "start,-" }, stop = { 0x10100, 120 } }

for a = 0, 5 do
  for b = 0, 9 do
    if a ~= b then
      S["talk_" .. ID[a] .. "_" .. ID[b]] = { ov = HIRO, p1 = a, p2 = b, beaten = OUTER[b] or 1, stop = { 13, 120 } }
      S["win_" .. ID[a] .. "_" .. ID[b]] = { ov = ENDI, p1 = a, p2 = b, beaten = OUTER[b] or 0, winner = 1, stop = { 1, 120 } }
    end
  end
  S["ruins_" .. ID[a]] = { ov = ENDI, p1 = a, p2 = (a + 1) % 6, beaten = 4, winner = 1, press = { [0x14] = "circle" },
                           stop = { 0x116, 700 } }
  S["victory_" .. ID[a]] = { ov = ENDI, p1 = a, p2 = 8, beaten = 8, winner = 1, press = { [0x14] = "circle" }, stop = { 0x116, 1000 } }
end
for b = 0, 9 do     -- every fighter's winning lines as 2P, every heroine's losing ones
  local a = (b + 1) % 6
  S["lose_" .. ID[a] .. "_" .. ID[b]] = { ov = ENDI, p1 = a, p2 = b, beaten = OUTER[b] or 0, winner = 2, stop = { 1, 120 } }
  S["draw_" .. ID[a] .. "_" .. ID[b]] = { ov = ENDI, p1 = a, p2 = b, beaten = OUTER[b] or 0, winner = 0, stop = { 1, 120 } }
end
S.versus_end = { ov = ENDI, mode = 1, p1 = 6, p2 = 7, winner = 1, stop = { 0x14, 60 } }
-- for the QA tour (tools/tour.py): what the scenes above don't show, a picture of each step
local function times(key, n) return (key .. ","):rep(n) .. "-" end
S.title_versus = { ov = TITL, result = 2, champion = 0, press = { [1] = "down,circle,-" }, stop = { 2, 90 } }
S.names_story = { ov = HIRO, result = 0, press = { [0] = "start", [10] = times("right", 5) }, every = 48, stop = { 10, 320 } }
S.names_versus = { ov = VS2P, mode = 1, press = { [0] = "start", [10] = times("right", 9) }, every = 48, stop = { 10, 520 } }
S.options_buttons = { ov = OPTI, go = { 1, 0x78 }, press = { [0x78] = "down,circle,down,circle,down,down,circle,-" },
                      every = 48, stop = { 0x79, 100 } }
S.options_values = { ov = OPTI, go = { 1, 0x64 }, press = { [0x64] = "right,right,circle,down,left,left,left,circle,-" }, every = 48,
                     stop = { 0x64, 480 } }
S.auto_choice = { ov = HIRO, result = 0, press = { [0] = "start", [10] = "circle", [2] = "right,circle", [3] = "right,circle" }, every = 24,
                  stop = { 4, 90 } }
for s = 0, 2 do     -- a double KO, 1P wins on time, 2P wins
  S["calls_" .. SPEAKERS[s] .. "_ko"] = { ov = LOAD, at = GAME, mode = 1, p1 = 0, p2 = 1, speaker = s, rounds = "kt2", shots = true,
                                          stop = { 0x30206, 10 } }
end
for p = 0, 9 do     -- fights: tour.lua plays 1P (PLAY=1)
  S["fight_" .. ID[p]] = { ov = LOAD, at = GAME, mode = 1, vscom = 1, p1 = p, p2 = (p + 5) % 10, speaker = 1, god = true, stop = { 0x10100, 1800 } }
end
S.demo = { ov = TITL, at = GAME, result = 2, stop = { 0x10100, 600 } }
S.continue = { ov = ENDI, p1 = 0, p2 = 1, beaten = 0, winner = 2, stop = { 10, 200 } }
S.continue_yes = { ov = ENDI, p1 = 0, p2 = 1, beaten = 0, winner = 2, press = { [10] = "start" }, stop = { 12, 10 } }
S.game_over = { ov = ENDI, p1 = 0, p2 = 1, beaten = 0, winner = 2, stop = { 11, 120 } }
S.credits = { ov = ENDI, p1 = 0, p2 = 8, beaten = 8, winner = 1, press = { [0x14] = "circle" }, every = 150, stop = { 0x216, 3700 } }

return S
