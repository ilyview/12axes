# Sincronizar com o 12axes original

`python3 scripts/upstream-sync/sync.py` traz o `main` de RomanCypherpunk/12axes (veja a docstring do script).
Sai com 3 quando não há nada novo.

Depois do script, com a árvore em estado de merge:

1. **Conflitos de código**: resolver à mão mantendo as funções do fork:
   - 14 eixos (`metodo`, `distribuicao`) e vetores com eixos ausentes (`sharedAxes`, `AxisValuesParser` com nulos);
   - configurações (`settings.ts`, `SettingsButton`), modo nya, ideologias próprias (`customIdeologies.ts`);
   - perfis de brincadeira (`joke-profiles.json`, `CatalogVisibility`), easter egg `hatred`, categoria `raw`;
   - `SafeSection` nos resultados, `effectiveResult`/`applyGoatMode` em `ResultsScreen.tsx`;
   - ELI5 nas páginas de ideologia (`eli5` no subject em `frontend/scripts/wiki-ssr.mjs`, caixa `e-whero-eli5` em
     `WikiProfilePage.tsx`/`wiki.css`) e no resultado (`PhraseSection`);
   - quiz pré-carregado na página inicial (`prefetchQuiz` em `services/quizApi.ts` e o efeito em `App.tsx`);
   - backend do fork: `VITE_API_URL=https://one2axes-mzql.onrender.com` em `frontend/.env.production` (e em `cute-mode.js`),
     nunca o `one2axes-backend` do upstream; o site é https://12axes-kleemoji.vercel.app;
   - marca "12 Axes" nos textos.
2. **Wiki engine** (`frontend/src/wiki/engine`): cópia em TS do backend. Precisa continuar com 14 eixos, eixo ausente
   fora do resultado (`axisResults`) e sem o easter egg (`catalogs.ts`). Regenerar o gabarito:
   `cd backend && ./mvnw -o test -Dtest=WikiParityFixtureTest -Dwiki.fixture=true`.
3. **Bússola**: `cd frontend && node scripts/compass-model.mjs` (o build também roda).
4. **Testes**: `cd backend && ./mvnw -o test` (só podem falhar os 4 conhecidos de títulos/quiz em fr/ru:
   `BookRecommendationTest.everyBookHasAFrench/RussianTitle`, `QuizLocalizationTest.quizInFrench/Russian…`),
   `cd frontend && npx vitest run && npx tsc -b && npm run build`, `python3 scripts/check_i18n.py`.
5. **ELI5 obrigatório**: toda ideologia (inclusive as novas do upstream) precisa de `eli5` no PT, no EN e em
   todos os idiomas gerados (`es`, `de`, `it`, `fr`, `ru`, `zh`, `hi`, `ja`). Ideologia nova sem `eli5`: escrever PT e EN
   no estilo das vizinhas e traduzir com `i18n-tools/sync.py` (extract/apply, que grava os hashes no lock).
   `python3 scripts/check_i18n.py` falha enquanto faltar algum.
   Depois do build, a caixa precisa estar nas páginas: `grep -L e-whero-eli5 frontend/dist/en/ideologies/*.html | grep -v -e hatred -e index`
   tem de sair vazio.
6. Commit `Merge upstream snapshot <sha> (<data>)` e push.
