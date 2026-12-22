-- Writes the scene list for scene_states.py from scenes.lua, so the two can't disagree. Run after every change there:
--   emu.py GAME.cue --out work/qa/list --frames 5 --script tools/debug/list_scenes.lua
--   then copy work/qa/list/scenes.tsv to tools/debug/scenes.tsv
local STATE = { [0] = 0x80097968, [4] = 0x80076094, [5] = 0x8008867C, [6] = 0x80087964, [7] = 0x80087404,
                [8] = 0x80082464, [9] = 0x8006FE48, [10] = 0x800717A0 }   -- as in warp.lua
local names, scenes = {}, dofile(ROOT .. "tools/debug/scenes.lua")
for name in pairs(scenes) do names[#names + 1] = name end
table.sort(names)
local out = { "# from scenes.lua by list_scenes.lua: scene, screen variable = value (warp.lua also checks overlay and screen)\n" }
for _, name in ipairs(names) do
  local s = scenes[name]
  out[#out + 1] = string.format("%s\t0x%X=0x%02X\n", name, STATE[s.at or s.ov], s.cards and 0x14 or s.stop[1] % 256)
end
L.write_file("scenes.tsv", table.concat(out))
L.log(#names .. " scenes")
