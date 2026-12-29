#!/usr/bin/env python3
"""Traz o que há de novo no 12axes original (RomanCypherpunk/12axes) para este fork.

    python3 scripts/upstream-sync/sync.py            verifica e, se houver novidade, faz o merge
    python3 scripts/upstream-sync/sync.py --check    só diz se há novidade (sai com 0 = há, 3 = nada novo)

O que o script faz (o mesmo processo usado à mão nos merges de 2026-11-20 e 2026-11-27):
1. Busca o main do upstream e acha o último snapshot já importado (commit "Upstream snapshot <sha>").
2. Cria um commit de snapshot com a árvore nova do upstream, filho do snapshot anterior, e faz o merge dele.
3. Catálogos (metadados, i18n, perfis, locks, STATE): merge item a item (merge_json.py). Entradas dos dois lados
   ficam; o que o upstream apagou continua no fork; vetores novos ou reauditados do upstream são convertidos para os
   14 eixos do fork (economia e moral sem as 5 perguntas que foram para metodo e distribuicao).
4. Respostas de auditoria novas ou alteradas no upstream: versão do upstream, com as 5 perguntas movidas para os
   blocos metodo/distribuicao (formato do arquivo preservado).
5. Arquivos que o upstream apagou (retratos etc.) voltam do fork.
6. Lista o que ainda está em conflito (código): isso fica para resolver à mão, com cuidado para manter as funções do
   fork (14 eixos, configurações, modo nya, ideologias próprias, perfis de brincadeira, categoria 'raw').
O commit e o push ficam com quem roda o script, depois dos testes (ver README.md).
"""
import json
import os
import re
import subprocess
import sys

UPSTREAM = 'https://github.com/RomanCypherpunk/12axes'
HERE = os.path.dirname(os.path.abspath(__file__))
MOVED = {'economia_01': 'metodo', 'moral_04': 'metodo', 'economia_08': 'distribuicao', 'moral_05': 'distribuicao', 'moral_08': 'distribuicao'}
DATA = 'backend/src/main/resources/data/'
CATALOG_FILES = (
    [DATA + f for f in ('ideologies.json', 'parties.json', 'personalities.json', 'countries.json')]
    + [DATA + f'i18n/{l}/{f}' for l in ('en', 'es', 'de', 'it', 'fr', 'ru', 'zh', 'hi', 'ja') for f in ('ideologies.json', 'parties.json', 'personalities.json', 'countries.json')]
    + [DATA + f for f in ('ideology-profiles.json', 'personality-profiles.json', 'parties-profiles.json', 'countries-profiles.json')]
    + [f'i18n-tools/locks/{l}.json' for l in ('es', 'de', 'it', 'fr', 'ru', 'zh', 'hi', 'ja')]
    + ['profile-audit/STATE.json']
)


def git(*args, check=True):
    return subprocess.run(['git', *args], check=check, capture_output=True, text=True).stdout.strip()


def last_snapshot():
    line = git('log', 'HEAD', '--grep=^Upstream snapshot ', '-1', '--format=%H %s')
    m = re.match(r'(\w+) Upstream snapshot (\w+)', line)
    if not m:
        sys.exit('Nenhum commit "Upstream snapshot <sha>" no histórico.')
    return m.group(1), m.group(2)


def exists_at(rev, path):
    return subprocess.run(['git', 'cat-file', '-e', f'{rev}:{path}'], capture_output=True).returncode == 0


def move_answers(path, snapshot):
    raw = git('show', f'{snapshot}:{path}')
    core = raw.lstrip('﻿').rstrip()
    expected = json.loads(core)
    text, moved = core, {}
    for qid, axis in MOVED.items():
        m = re.search(r'"%s"\s*:\s*"(\w+)"' % qid, text)
        if not m:
            continue
        moved.setdefault(axis, {})[qid] = m.group(1)
        start, end = m.span()
        before = re.search(r',\s*$', text[:start])
        if before:
            text = text[:before.start()] + text[end:]
        else:
            after = re.match(r'\s*,\s*', text[end:])
            text = text[:start] + text[end + after.end():]
    if moved:
        add = ''.join(',\n  "%s": %s' % (axis, json.dumps({'answers': answers}, ensure_ascii=False)) for axis, answers in moved.items())
        i = text.rstrip().rfind('}')
        text = text[:i].rstrip() + add + '\n' + text[i:]
    for qid, axis in MOVED.items():
        src = qid.split('_')[0]
        if qid in expected.get(src, {}).get('answers', {}):
            expected.setdefault(axis, {'answers': {}})['answers'][qid] = expected[src]['answers'].pop(qid)
    assert json.loads(text) == expected, path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(text + '\n')


def main():
    root = git('rev-parse', '--show-toplevel')
    os.chdir(root)
    if git('status', '--porcelain'):
        sys.exit('A árvore de trabalho não está limpa; faça commit ou descarte antes.')
    git('fetch', '-q', '--depth', '50', UPSTREAM, 'main')
    upstream = git('rev-parse', 'FETCH_HEAD')
    snap_commit, snap_sha = last_snapshot()
    if upstream.startswith(snap_sha) or git('rev-parse', 'FETCH_HEAD^{tree}') == git('rev-parse', f'{snap_commit}^{{tree}}'):
        print(f'Nada novo: o upstream está em {upstream[:7]}, já importado.')
        sys.exit(3)
    date = git('log', '-1', '--format=%cs', 'FETCH_HEAD')
    print(f'Novidade no upstream: {snap_sha} -> {upstream[:7]} ({date})')
    if '--check' in sys.argv:
        return
    tree = git('rev-parse', 'FETCH_HEAD^{tree}')
    snapshot = git('commit-tree', tree, '-p', snap_commit, '-m',
                   f'Upstream snapshot {upstream[:7]} ({date})\n\nImported from RomanCypherpunk/12axes at {upstream[:7]}; '
                   f'parent is the previous upstream snapshot ({snap_sha}).')
    git('branch', '-f', 'upstream-snapshot', snapshot)
    subprocess.run(['git', 'merge', '--no-commit', '--no-ff', snapshot], capture_output=True, text=True)

    env = dict(os.environ, BASE=snap_commit, THEIRS=snapshot)
    files = [f for f in CATALOG_FILES if exists_at('HEAD', f) or exists_at(snapshot, f)]
    subprocess.run([sys.executable, os.path.join(HERE, 'merge_json.py'), *files], check=True, env=env)
    for f in files:
        if os.path.exists(f):
            git('add', f)

    changed = git('diff', '--name-status', snap_commit, snapshot).splitlines()
    for line in changed:
        status, *paths = line.split('\t')
        path = paths[-1]
        if path.startswith('profile-audit/answers/') and status[0] in 'AMR':
            move_answers(path, snapshot)
            git('add', path)
        elif status == 'D' and exists_at('HEAD', path):
            git('checkout', 'HEAD', '--', path)
            git('add', path)

    # totais do STATE pelo número real de perfis
    state = json.load(open('profile-audit/STATE.json', encoding='utf-8'))
    for catalog, f in (('personality', 'personality-profiles.json'), ('ideology', 'ideology-profiles.json'),
                       ('country', 'countries-profiles.json'), ('party', 'parties-profiles.json')):
        state[catalog]['totalProfiles'] = len(json.load(open(DATA + f, encoding='utf-8')))
    open('profile-audit/STATE.json', 'w', encoding='utf-8').write(json.dumps(state, ensure_ascii=False, indent=2) + '\n')
    git('add', 'profile-audit/STATE.json')

    conflicts = git('diff', '--name-only', '--diff-filter=U').splitlines()
    print('\nCommits novos do upstream:')
    print(git('log', '--oneline', f'{snap_sha}..FETCH_HEAD', check=False) or '(histórico raso; veja o diff)')
    if conflicts:
        print('\nAinda em conflito (resolver à mão, mantendo as funções do fork):')
        print('\n'.join(conflicts))
    else:
        print('\nSem conflitos pendentes. Rode os testes antes do commit.')


if __name__ == '__main__':
    main()
