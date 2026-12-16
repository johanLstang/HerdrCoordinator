# E-17 · Slutverifiering

[PR #17](https://github.com/johanLstang/HerdrCoordinator/pull/17) · `64db7e063012599c4682e94f29098aa0d588ebd4` på main · 2026-12-16.

Coordinator granskade `50d77a9c0ab1019e71f6e7688b2e991a960e363f` mot `94a08a7908188da39605b41eb5a094d4d4269d8a`. GitHub visade en konfliktfri PR. Integration och Coordinator använde GitAdapter med manuellt verifierade utvecklingsworktrees, separata SHA-kontroller och --no-ff. Inga produktkörningar konstruerades för dessa operationer. Slutmerge och verifiering gjordes i ren klon för att bevara lokalt arbete.

- A1. [Pilot](../runtime/F-69.md) med ett verkligt TeamPlayer-kort och en av tre Workers. Den installerade värden återupptog samma Codex-tråd för [korrigering och ny review](../runtime/F-70.md). [HerdrTests PR #1](https://github.com/johanLstang/HerdrTests/pull/1) gick till pilot/v2-e17-edgpq4 med verifierad merge bb40721 och båda nivåerna Done på HerdrCoordinator-boarden.
- A2. En identisk start och upprepad leverans på Pi gav samma operationer och mergeobjekt. Förlorad rapportkvittens och avbrutna skrivsvar efter Git respektive TeamPlayer provades med riktig Git, SQLite, bubblewrap och kontrollerade adaptersvar i separata integrationstester.
- A3. Självgranskning och ändrat underlag avvisades. [Verifierat mål](../runtime/F-71.md) provades mot lokal main med simulerad PR och mot alternativ gren med riktig GitHub PR. Ingen V1-pilot ändrades. V2:s projektkö uppgraderas till schema 4. F-71 omfattar en task per prov-epic. Uppdrag från samtalsplan följer i E-18.
- Epic, merge och publicerad main fick alla 77 godkända prov med privat HERDR_REAL_CODEX_BINARY. Även Ruff, bygge, konfigurationskontroll och git diff --check passerade.

```bash
set -eo pipefail
uv run --locked ruff check .
uv build --offline 2>&1 |tail -4
uv run --locked herdr-coordinator --config herdr.example.toml --check
export HERDR_REAL_CODEX_BINARY="$runtime/bin/codex"
uv run --locked pytest -q tests/test_project_delivery.py tests/test_project_integration.py tests/test_project_review.py tests/test_project_team.py tests/test_project_slots.py tests/test_assignment_authority.py tests/test_codex_execution.py tests/test_pin_codex.py
```

Alla tre tasks är Done. TeamPlayers epicstatus och beskrivning är uppdaterade och återlästa. Nästa kandidat är F-72.
