---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

i have this psych engine script and want the same thing in v-slice:

function onCreate()
  makeLuaSprite('flash', '', 0, 0)
  makeGraphic('flash', 1280, 720, 'FFFFFF')
  setObjectCamera('flash', 'other')
  setProperty('flash.alpha', 0)
  addLuaSprite('flash', true)
end
function goodNoteHit(id, dir, noteType, sus)
  if noteType == 'Bomb' then
    setProperty('flash.alpha', 1)
    doTweenAlpha('f', 'flash', 0, 0.5, 'linear')
    setProperty('health', getProperty('health') - 0.4)
  end
end
