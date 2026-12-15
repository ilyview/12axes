"""Merge 3 vias dos JSONs de catalogo: base = snapshot anterior do upstream, ours = HEAD, theirs = snapshot novo.

Uso (o sync.py chama sozinho): BASE=<snapshot anterior> THEIRS=<snapshot novo> python3 merge_json.py <arquivos...>

- Listas de objetos com chave (id / ideologyId / ...): por item e por campo.
- Campo alterado so de um lado vence; alterado dos dois lados com valores diferentes: vence o nosso,
  exceto `vector` dos perfis, que vem do upstream (reauditoria) convertido para 14 eixos.
- Dicionarios (locks, STATE): merge recursivo com a mesma regra; listas de ids (STATE done/pending) unem.
"""
import json, subprocess, sys, re

import os
R = subprocess.check_output(['git', 'rev-parse', '--show-toplevel']).decode().strip()
BASE, OURS, THEIRS = os.environ['BASE'], 'HEAD', os.environ['THEIRS']
MOVED = {'economia_01': 'metodo', 'moral_04': 'metodo', 'economia_08': 'distribuicao', 'moral_05': 'distribuicao', 'moral_08': 'distribuicao'}
CATALOG_OF_PROFILES = {'ideology-profiles.json': 'ideology', 'personality-profiles.json': 'personality',
                       'countries-profiles.json': 'country', 'parties-profiles.json': 'party'}


def show(rev, path):
    try:
        return subprocess.check_output(['git', 'show', f'{rev}:{path}'], cwd=R, stderr=subprocess.DEVNULL).decode('utf-8-sig')
    except subprocess.CalledProcessError:
        return None


def load(rev, path):
    t = show(rev, path)
    return None if t is None else json.loads(t)


sys.path.insert(0, R + '/profile-audit')
# agreePole das perguntas como o upstream as tem (12 eixos, antes da mudança para metodo e distribuicao).
OLD_POOL = {q['id']: q for q in json.loads(show(THEIRS, 'backend/src/main/resources/data/questions-pool.json'))}


def legacy_axis_score(answers_doc, axis, exclude):
    """Media do eixo como no vetor antigo (perguntas + arquetipo), com os agreePole de antes da mudanca."""
    import profile_vector as pv
    s = w = 0.0
    for qid, ans in answers_doc.get(axis, {}).get('answers', {}).items():
        if qid in exclude:
            continue
        q = OLD_POOL.get(qid)
        if q is None:  # pergunta trocada no pool: a resposta antiga nao conta (como no profile_vector.py)
            continue
        v = pv.SCORE[ans]
        s += v if q['agreePole'] == 'LEFT' else 1 - v
        w += 1
    ch = answers_doc.get('archetype') or {}
    for q in pv.archetype_questions():
        opt = next((o for o in q['options'] if o['id'] == ch.get(q['id'])), None)
        if opt and axis in opt['effects']:
            s += opt['effects'][axis] / 100
            w += 1
    return 100 * s / w if w else None


def convert_vector(catalog, pid, vector):
    """Vetor de 12 eixos do upstream -> sem as 5 perguntas movidas em economia e moral."""
    if 'metodo' in vector or 'distribuicao' in vector:
        return vector
    doc = load(THEIRS, f'profile-audit/answers/{catalog}/{pid}.json')
    if not doc:
        print(f'  aviso: sem answers para {catalog}/{pid}; economia/moral ficam como no upstream')
        return vector
    out = dict(vector)
    for ax in ('economia', 'moral'):
        full = legacy_axis_score(doc, ax, ())
        without = legacy_axis_score(doc, ax, MOVED)
        if full is None or without is None or ax not in out:
            continue
        out[ax] = round(min(100, max(0, out[ax] + without - full)), 1)
    return out


def key_of(items):
    for k in ('id', 'ideologyId', 'personalityId', 'countryId', 'partyId'):
        if items and all(isinstance(i, dict) and k in i for i in items):
            return k
    return None


def merge_value(b, o, t, path, vector_hook=None):
    if o == t:
        return o
    if b == o:
        return t
    if b == t:
        return o
    if isinstance(o, dict) and isinstance(t, dict):
        b = b if isinstance(b, dict) else {}
        out = {}
        for k in list(o) + [k for k in t if k not in o]:
            if k == 'vector' and vector_hook:
                out[k] = vector_hook(t.get(k)) if k in t else o.get(k)
                continue
            if k in o and k in t:
                out[k] = merge_value(b.get(k), o[k], t[k], path + [k], vector_hook)
            elif k in o:
                if k in b and b[k] == o[k]:
                    continue  # removido no upstream, intacto aqui
                out[k] = o[k]
            else:
                if k in b and b[k] == t[k]:
                    continue  # removido aqui
                out[k] = t[k]
        return out
    if isinstance(o, list) and isinstance(t, list):
        k = key_of(o + t)
        if k:
            return merge_list(b or [], o, t, k, path)
        if all(isinstance(x, str) for x in o + t):
            bs = set(b or [])
            res = [x for x in o if not (x in bs and x not in t)]
            res += [x for x in t if x not in res and x not in bs]
            return res
    print(f'  conflito em {"/".join(map(str, path))}: fica o nosso')
    return o


def merge_list(b, o, t, k, path):
    B = {x[k]: x for x in b}
    O = {x[k]: x for x in o}
    T = {x[k]: x for x in t}
    out = []
    for x in o:
        i = x[k]
        if i in T:
            if path and path[0] in CATALOG_OF_PROFILES:
                # Perfil: o vetor reauditado no upstream vence (convertido); senao fica o nosso.
                cat = CATALOG_OF_PROFILES[path[0]]
                base_vec = B.get(i, {}).get('vector')
                tv = T[i].get('vector')
                item = dict(x)
                if tv != base_vec:
                    item['vector'] = convert_vector(cat, i, tv)
                    print(f'  vetor do upstream (reauditoria): {i}')
                out.append(item)
            else:
                out.append(merge_value(B.get(i), x, T[i], path + [i]))
        else:
            # Removido no upstream: o fork mantem (so acrescentamos o que falta).
            out.append(x)
    for x in t:
        i = x[k]
        if i in O or i in B:
            continue
        if path and path[0] in CATALOG_OF_PROFILES:
            x = dict(x)
            x['vector'] = convert_vector(CATALOG_OF_PROFILES[path[0]], i, x['vector'])
        out.append(x)
    return out


def dump_like(path_rel, data):
    raw = show(OURS, path_rel) or ''
    text = json.dumps(data, ensure_ascii=False, indent=2) + ('\n' if raw.endswith('\n') else '')
    open(f'{R}/{path_rel}', 'w', encoding='utf-8').write(text)


if __name__ == '__main__':
    for p in sys.argv[1:]:
        print(p)
        b, o, t = load(BASE, p), load(OURS, p), load(THEIRS, p)
        name = p.split('/')[-1]
        merged = merge_value(b, o, t, [name])
        dump_like(p, merged)
