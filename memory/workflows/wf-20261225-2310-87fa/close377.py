#!/usr/bin/env python3
"""Close #377 (E2-T7) as not planned, board Status Closed. Each part only if not done."""
import json, time
import publish_v31 as p

PATH = 'context/finadvisor/epic/E2-llm-gateway/tickets/E2-T7-bedrock-adapter-stub.md'
TEXT = 'Removed 2026-12-25 (D40): OpenAI is the only model provider, so the local Ollama route is not built.'
get = lambda: p.live([377])[377]

i = get()
title, body = p.title_of(p.parse(p.read(p.OLD, PATH))[0]), p.render(PATH, p.OLD, p.numbers())
assert i['title'] == title and p.norm(i['body']) == p.norm(body), ('live text differs', p.diff(body, i['body']))
others = [c['body'] for c in i['comments'] if c['body'] != TEXT]
print('comments before:', len(i['comments']), others)
assert not others, 'a person or bot added a comment: stop'
p.writes = True
if not i['comments']:
    p.gh_write('issue', 'comment', '377', '-R', p.REPO, '--body', TEXT)
if i['state'] != 'CLOSED':
    p.gh_write('issue', 'close', '377', '-R', p.REPO, '--reason', 'not planned')
time.sleep(20)  # automations may set Status after the close
item = p.board_items()[377]
if item.get('status') != 'Closed':
    p.set_fields(item['id'], {'Status': 'Closed'})
    time.sleep(20)
i = get()
print('#377', i['state'], i['stateReason'], 'board', p.board_items()[377].get('status'), 'comments', len(i['comments']))
