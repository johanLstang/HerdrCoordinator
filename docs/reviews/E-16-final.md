# E-16 · Slutverifiering

[PR #16](https://github.com/johanLstang/HerdrCoordinator/pull/16) · `7c89d984707a6fa25e79ca058fd0d84d4e6f305e` på main · 2026-12-16.

Coordinator granskade `fd061e8a238f965f8a5333f9d005c180ebc2fea3` mot `20646e5f6fef158c7a6f3d4081a58f1a281a3b26`. GitHub visade en konfliktfri PR. Integration och Coordinator använde GitAdapter med manuellt verifierade utvecklingsworktrees, separata SHA-kontroller och --no-ff. Inga produktkörningar konstruerades för dessa operationer. Slutmerge och verifiering gjordes i ren klon för att bevara lokalt arbete.

- A1. Installerad wheel på Pi i separat Herdr-server. Konkurrerande starter utmynnade i en värd per projekt och dubbelstart återgav en Coordinator samt tre unika Workers. Verklig omstart med samma kvittens. Se [F-66](../runtime/F-66.md).
- A2. SIGTERM före tredje Workerns sessionskvittens. Efter konstaterad processfrånvaro ersattes endast Worker-3. Tre övriga processer, Codex-ID:n och en orelaterad flik bevarades. Se [F-67](../runtime/F-67.md).
- A3. Separat läsprofil utan uppdragsverktyg, tre lediga platser och inga tilldelningar efter uppgradering av V2 till user_version 2. Stabila Worker-ID:n efter stopp och ny start. V1:s gräns två provades i F-68:s 133 godkända tester. Se [F-68](../runtime/F-68.md).
- Epic, merge och publicerad main fick alla 107 godkända tester. Kommandot var `uv run --locked pytest -q tests/test_project_host.py tests/test_registration.py tests/test_project_start.py tests/test_persistence.py tests/test_process_ownership.py tests/test_project_team.py tests/test_assignment_authority.py tests/test_herdr_restart.py tests/test_project_slots.py tests/test_pin_codex.py tests/test_codex_execution.py` med privat F65_READ_PROFILE och HERDR_REAL_CODEX_BINARY. Även `uv run --locked ruff check .`, `uv build --offline`, `uv run --locked herdr-coordinator --config herdr.example.toml --check` och diffkontroll passerade. Endast lediga agentstarter provades i denna epic. Tilldelning av verkligt kort följer i E-17.

Alla tre tasks är Done. TeamPlayers epicstatus och beskrivning är uppdaterade och återlästa. Nästa kandidat är F-69.
