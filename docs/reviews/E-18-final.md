# E-18 · Slutverifiering

[PR #18](https://github.com/johanLstang/HerdrCoordinator/pull/18) · `eb34b112271be3456638429aa5c4388251846926` på main · 2026-12-16.

Coordinator granskade `474ec99310447dcaeaaae45016282a49c62720ef` mot `5a2124e110d8773b53467c85d66065dcb1de9281`. GitHub visade en konfliktfri PR. Integration och Coordinator använde GitAdapter med manuellt verifierade utvecklingsworktrees, separata SHA-kontroller och --no-ff. Inga produktkörningar konstruerades för dessa operationer. Slutmerge och verifiering gjordes i ren klon för att bevara lokalt arbete.

## Resultat och beslut efter första användarpiloten

- A1. Två lokala utkast, ett uttalat beslut. Ett gammalt revisions-ID avvisades. Status och utkast gav inga kort. Se [F-72](../runtime/F-72.md).
- A2. Prov med riktig TeamPlayer, simulerat svarsbortfall, befintliga ID:n och samtidig redigering. Återläsning gav två avsedda kort, inga extra. Se [F-73](../runtime/F-73.md).
- A3. Operatörens revision `d0369942-f815-41e7-a0ae-304b6e9a71a0` kördes med en Coordinator och tre Workers på Pi:n. Tre filändringar granskades och integrerades var för sig. Analysen fick ett separat godkännande på källrevisionen utan tom commit. [HerdrTests PR #2](https://github.com/johanLstang/HerdrTests/pull/2) gav `f998b0242d3d5c52b4fc6eba4da29295e9390746` på `pilot/v2-e18-edgpq4`. Alla elva tester passerade. Upprepad beställning gav samma resultat. Alla platser var lediga efteråt. Se [F-74](../runtime/F-74.md).

Pilotens beroendekedja fungerade utan manuella kort eller rutinbeslut. Nästa prov behöver skilja verkligt oberoende uppdrag från överlappande skrivningar. Behåll serialiserad integration och testa med en fjärde väntande uppgift. Den lokala kön migreras till schema 6. V1:s databas och HerdrTests main lämnades orörda.

## Kontroller

Ruff, offlinebygge, konfigurationskontroll och 54 tester passerade på epicen och på mergecommitten med det låsta Codex-paketet. F-74:s bredare urval gav 184 godkända tester före och efter taskmerge.

```sh
uv run --locked ruff check .
uv build --offline
uv run --locked herdr-coordinator --config herdr.example.toml --check
uv run --locked pytest -q tests/test_conversation.py tests/test_plan_cards.py tests/test_plan_execution.py tests/test_project_slots.py tests/test_project_integration.py tests/test_pin_codex.py tests/test_codex_execution.py
```

Efter publicering kontrollerades SHA, träd, diff och Ruff igen. De 24 testerna i test_conversation.py, test_plan_cards.py och test_plan_execution.py passerade på main.

Alla tre tasks är Done. TeamPlayers epicstatus och beskrivning är uppdaterade och återlästa. Nästa kandidat är F-75.
