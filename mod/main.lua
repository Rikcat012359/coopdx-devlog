-- name: DevLog Bridge
-- description: Ponte entre o sm64coopdx e o DevLog.exe: mostra valores em tempo real e deixa o exe alterá-los.

-- As mecânicas ficam em mechanics.lua (mesma pasta). O jogo carrega todos os .lua da raiz do mod
-- sozinho, em qualquer ordem, então NÃO usamos require() e este arquivo não depende da ordem.

local SEND_EVERY = 6  -- envia o estado a cada N frames
local MAX_LEN    = 240 -- limite de tamanho do valor guardado em mod_storage

local m = gMarioStates[0]

local watched = {}
local order = {}

local function devlog_watch(name, getter, setter)
    if not watched[name] then table.insert(order, name) end
    watched[name] = { get = getter, set = setter }
end

-- Variáveis livres declaradas em mechanics.lua (DEVLOG_VARS) viram observáveis aqui.
DEV = DEV or {}
DEVLOG_VARS = DEVLOG_VARS or {}
local registeredVars = 0
local function register_pending_vars()
    while registeredVars < #DEVLOG_VARS do
        registeredVars = registeredVars + 1
        local name = DEVLOG_VARS[registeredVars]
        devlog_watch(name, function() return DEV[name] end, function(v) DEV[name] = v end)
    end
end

devlog_watch("pos.x",      function() return m.pos.x end,      function(v) m.pos.x = v end)
devlog_watch("pos.y",      function() return m.pos.y end,      function(v) m.pos.y = v end)
devlog_watch("pos.z",      function() return m.pos.z end,      function(v) m.pos.z = v end)
devlog_watch("vel.y",      function() return m.vel.y end,      function(v) m.vel.y = v end)
devlog_watch("forwardVel", function() return m.forwardVel end, function(v) m.forwardVel = v end)
devlog_watch("health",     function() return m.health end,     function(v) m.health = v end)
devlog_watch("numCoins",   function() return m.numCoins end,   function(v) m.numCoins = v end)
devlog_watch("action",     function() return m.action end,     function(v) set_mario_action(m, math.floor(v), 0) end)

local function fmt(v)
    if type(v) == "number" then
        if v == math.floor(v) then return string.format("%d", v) end
        return string.format("%.1f", v)
    end
    return tostring(v)
end

local lastState = ""
local lastResult = "nunca enviou"

local function send_state()
    local parts, len = {}, 0
    for _, name in ipairs(order) do
        local ok, val = pcall(watched[name].get)
        if ok and val ~= nil then
            local item = name .. "=" .. fmt(val)
            if len + #item + 1 > MAX_LEN then break end
            table.insert(parts, item)
            len = len + #item + 1
        end
    end
    lastState = table.concat(parts, ";")
    local ok, res = pcall(mod_storage_save, "state", lastState)
    lastResult = ok and ("ok (" .. tostring(res) .. ")") or ("ERRO: " .. tostring(res))
end

-- comando: seq|nome|valor  (vários separados por ~)
local lastSeq = 0
local applied = 0
local function read_commands()
    local ok, cmd = pcall(mod_storage_load, "cmd")
    if not ok or cmd == nil or cmd == "" then return end
    for item in string.gmatch(cmd, "[^~]+") do
        local seq, name, value = string.match(item, "^(%d+)|([^|]+)|(.*)$")
        seq = tonumber(seq)
        if seq and seq > lastSeq then
            lastSeq = seq
            local w = watched[name]
            local num = tonumber(value)
            if w and w.set and num ~= nil then
                pcall(w.set, num)
                applied = applied + 1
            end
        end
    end
    pcall(mod_storage_remove, "cmd")
end

local frame = 0
hook_event(HOOK_UPDATE, function()
    frame = frame + 1
    if frame % SEND_EVERY ~= 0 then return end
    register_pending_vars()
    read_commands()
    send_state()
end)

-- Diagnóstico dentro do jogo: digite /devlog no chat
hook_chat_command("devlog", "mostra o estado da ponte com o DevLog.exe", function()
    djui_chat_message_create("[DevLog] mod ativo. variaveis: " .. #order .. " | comandos aplicados: " .. applied)
    djui_chat_message_create("[DevLog] ultimo envio: " .. lastResult)
    djui_chat_message_create("[DevLog] estado: " .. lastState)
    return true
end)

hook_event(HOOK_ON_MODS_LOADED, function()
    djui_chat_message_create("[DevLog] mod carregado. Digite /devlog para diagnostico.")
end)
