# E-14 · Slutverifiering

[PR #14](https://github.com/johanLstang/HerdrCoordinator/pull/14) · `521b79d56a4482335779e897f90fb00f0b448d74` på main · 2026-12-16.

Coordinator granskade `8ecf77f5de5076ceae66b3c5c110b496fd84d106` mot `6369319ca8047886ce580a343ec3e31e86bd7430`. GitHub visade en konfliktfri PR. Integration och Coordinator använde GitAdapter med manuellt verifierade utvecklingsworktrees, separata SHA-kontroller och --no-ff. Inga produktkörningar konstruerades för dessa operationer. Slutmerge och verifiering gjordes i ren klon för att bevara lokalt arbete.

- A1. [Verkligt Pi-prov](../runtime/F-60.md) med fyra privata Codex-processer i Herdr. Tre automatiska kvittenser. Start 7,001 s och total tid 73,127 s. Det interaktiva samtalsgränssnittet återstår.
- A2. [Arkivkontroll](../teamplayer/F-24-lasning.md) med fryst V1-graf och separat verklig MCP-läsning. 59 synliga av 155 i V1-bilden. Live 22/86 synliga och 39/96 arkiverade epics/tasks. Inget arkiverat kort körbart.
- A3. Nekade anrop och skrivförsök vid A → B → A. Frågan låg kvar i Worker 2. [Beslut](../runtime/F-62.md) om neutral läsprofil och uppdragsbundna verktyg. Inga ändringar av V1-profilen eller SQLite-schemat. Vid omstart nekas gamla tilldelningar. Beständig återhämtning provas i senare epics.

Samma kontroller på epic och main-merge med HERDR_REAL_CODEX_BINARY satt till den verifierade ARM64-binären 0.174.0. Samtliga passerade, 131 + 7 tester. Efter push passerade dessutom 89 efterkontroller i test_f60_probe, test_assignment_authority och test_teamplayer_reader samt läsning av den verkliga boarden.

```bash
uv run --locked ruff check .
uv build --offline 2>&1 |tail -4
uv run --locked herdr-coordinator --config herdr.example.toml --check
uv run --locked pytest -q tests/test_pin_codex.py tests/test_codex_execution.py tests/test_f60_probe.py tests/test_assignment_authority.py tests/test_mcp.py tests/test_teamplayer_reader.py tests/test_teamplayer_writer.py
uv run --locked pytest -q tests/test_task_selection.py tests/test_coordinator_claim.py tests/test_teamplayer_sync.py -k f61
```

Ändringarna berör domänkontrakt, urval, synk och provkod. Inga nya beroenden eller ändringar av produktens installationsprofil. Testerna är riktade till de ändrade delarna. Hela V1-sviten kördes inte om.

Alla tre tasks är Done. TeamPlayers epicstatus och beskrivning är uppdaterade och återlästa. Nästa kandidat är F-63.
