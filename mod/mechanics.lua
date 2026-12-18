-- MECÂNICAS: edite este arquivo no GitHub e use "Sincronizar mod" no DevLog.exe.
-- Funciona em qualquer ordem de carregamento: só declara variáveis e registra hooks.

DEV = DEV or {}
DEVLOG_VARS = DEVLOG_VARS or {}

-- devlog_var("nome", padrão): cria uma variável que o exe mostra e altera ao vivo (leia como DEV.nome)
local function devlog_var(name, default)
    DEV[name] = default
    table.insert(DEVLOG_VARS, name)
end

devlog_var("jump_boost", 0)   -- soma à velocidade vertical ao começar um pulo
devlog_var("lock_health", 0)  -- 1 = vida sempre cheia

local prevAction = 0

hook_event(HOOK_MARIO_UPDATE, function(m)
    if m.playerIndex ~= 0 then return end

    local jumping = (m.action == ACT_JUMP or m.action == ACT_DOUBLE_JUMP or m.action == ACT_TRIPLE_JUMP)
    if jumping and m.action ~= prevAction then
        m.vel.y = m.vel.y + DEV.jump_boost
    end
    prevAction = m.action

    if DEV.lock_health == 1 then m.health = 0x880 end
end)
