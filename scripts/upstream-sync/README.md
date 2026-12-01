# Sincronizar com o 12axes original

`python3 scripts/upstream-sync/sync.py` traz o `main` de RomanCypherpunk/12axes (veja a docstring do script).
Sai com 3 quando não há nada novo.

Depois do script, com a árvore em estado de merge:

1. **Conflitos de código**: resolver à mão mantendo as funções do fork:
   - 14 eixos (`metodo`, `distribuicao`) e vetores com eixos ausentes (`sharedAxes`, `AxisValuesParser` com nulos);
   - configurações (`settings.ts`, `SettingsButton`), modo nya, ideologias próprias (`customIdeologies.ts`);
   - perfis de brincadeira (`joke-profiles.json`, `CatalogVisibility`), easter egg `hatred`, categoria `raw`;
   - `SafeSection` nos resultados, `effectiveResult`/`applyGoatMode` em `ResultsScreen.tsx`;
   - marca "12 Axes" nos textos.
2. **Wiki engine** (`frontend/src/wiki/engine`): cópia em TS do backend. Precisa continuar com 14 eixos, eixo ausente
   fora do resultado (`axisResults`) e sem o easter egg (`catalogs.ts`). Regenerar o gabarito:
   `cd backend && ./mvnw -o test -Dtest=WikiParityFixtureTest -Dwiki.fixture=true`.
3. **Bússola**: `cd frontend && node scripts/compass-model.mjs` (o build também roda).
4. **Testes**: `cd backend && ./mvnw -o test` (só podem falhar os 4 conhecidos de títulos/quiz em fr/ru:
   `BookRecommendationTest.everyBookHasAFrench/RussianTitle`, `QuizLocalizationTest.quizInFrench/Russian…`),
   `cd frontend && npx vitest run && npx tsc -b && npm run build`, `python3 scripts/check_i18n.py`.
5. Commit `Merge upstream snapshot <sha> (<data>)` e push.
