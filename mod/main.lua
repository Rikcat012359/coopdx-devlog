-- name: DevLog Bridge
-- description: Ponte entre o sm64coopdx e o DevLog.exe: mostra valores em tempo real e deixa o exe alterá-los.
-- (As mecânicas ficam em mechanics.lua; edite no repositório e use "Sincronizar mod" no exe.)

local SEND_EVERY = 6 -- envia o estado a cada N frames

local m = gMarioStates[0]

local watched = {}
local order = {}

function devlog_watch(name, getter, setter)
    if not watched[name] then table.insert(order, name) end
    watched[name] = { get = getter, set = setter }
end

-- Variáveis livres: o seu código lê DEV.nome e o exe altera ao vivo.
DEV = {}
function devlog_var(name, default)
    DEV[name] = default
    devlog_watch(name, function() return DEV[name] end, function(v) DEV[name] = v end)
end

devlog_watch("pos.x",      function() return m.pos.x end,      function(v) m.pos.x = v end)
devlog_watch("pos.y",      function() return m.pos.y end,      function(v) m.pos.y = v end)
devlog_watch("pos.z",      function() return m.pos.z end,      function(v) m.pos.z = v end)
devlog_watch("vel.y",      function() return m.vel.y end,      function(v) m.vel.y = v end)
devlog_watch("forwardVel", function() return m.forwardVel end, function(v) m.forwardVel = v end)
devlog_watch("health",     function() return m.health end,     function(v) m.health = v end)
devlog_watch("numCoins",   function() return m.numCoins end,   function(v) m.numCoins = v end)
devlog_watch("action",     function() return m.action end,     function(v) set_mario_action(m, math.floor(v), 0) end)

-- Suas mecânicas (arquivo mechanics.lua, na mesma pasta)
require("mechanics")

local frame = 0
local lastSeq = 0

local function fmt(v)
    if type(v) == "number" then
        if v == math.floor(v) then return string.format("%d", v) end
        return string.format("%.3f", v)
    end
    return tostring(v)
end

local function send_state()
    local parts = {}
    for _, name in ipairs(order) do
        local ok, val = pcall(watched[name].get)
        if ok and val ~= nil then
            table.insert(parts, name .. "=" .. fmt(val))
        end
    end
    mod_storage_save("state", table.concat(parts, ";"))
end

-- formato do comando: seq|nome|valor  (vários separados por ~)
local function read_commands()
    local cmd = mod_storage_load("cmd")
    if cmd == nil or cmd == "" then return end
    for item in string.gmatch(cmd, "[^~]+") do
        local seq, name, value = string.match(item, "^(%d+)|([^|]+)|(.*)$")
        seq = tonumber(seq)
        if seq and seq > lastSeq then
            lastSeq = seq
            local w = watched[name]
            local num = tonumber(value)
            if w and w.set and num ~= nil then pcall(w.set, num) end
        end
    end
    mod_storage_remove("cmd")
end

hook_event(HOOK_UPDATE, function()
    frame = frame + 1
    if frame % SEND_EVERY ~= 0 then return end
    read_commands()
    send_state()
end)
