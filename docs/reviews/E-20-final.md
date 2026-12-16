# E-20 · Slutverifiering

[PR #20](https://github.com/johanLstang/HerdrCoordinator/pull/20) · `183d8f931f3b174267238280e8367e5c9d574b26` på main · 2026-12-16.

Coordinator granskade `af4c93ee316e4df34ad967c5b3b5d2ada1aadb70` mot `67e562c5128cf1c953fefc950257689208b3d3aa`. GitHub visade en konfliktfri PR. Integration och Coordinator använde GitAdapter med manuellt verifierade utvecklingsworktrees, separata SHA-kontroller och --no-ff. Inga produktkörningar konstruerades för dessa operationer. Slutmerge och verifiering gjordes i ren klon för att bevara lokalt arbete.

- A1. [Översikt](../runtime/F-78.md) med tre samtidiga Workers, köad D och simulerat TeamPlayer-avbrott. Senast lyckade observation för källan visas och passiva händelser förblir orörda.
- A2. [Operatörssvar](../runtime/F-79.md) med samtidiga frågor, avbruten kvittens och återöppnad projektvärd. Originalsessionen, review och slutfil bevarade 007.
- A3. [Paus och beslutslogg](../runtime/F-80.md). B slutfördes medan A var pausad och C väntade på beslut. 21 poster återskapades identiskt. Godkänd ny generation och nya granskningar föregick slutleveransen.

## Utvärdering inför driftprov

På Pi:n användes avgränsade Herdr-servrar och Codex-sessioner, riktiga Git-arbetskopior och SQLite. Planförslagen var fasta och kort samt externa PR:er simulerades. Samtidighet, svar och återupptagning fungerade tillsammans. Behåll kravet på avstämning före ny tilldelning i E-21. Avbrott med verklig SSH, omstart av Pi:n och fullständig körning i två projekt med TeamPlayer återstår i E-21 och E-22.

61 tester passerade före och efter F-80-integrationen. Följande kommandon passerade med exitkod 0 på epic och slutmerge, inklusive 58 tester per körning med HERDR_REAL_CODEX_BINARY satt till den avgränsade provversionen.

```sh
uv run --locked ruff check .
uv build --offline 2>&1 |tail -4
uv run --locked herdr-coordinator --config herdr.example.toml --check
uv run --locked pytest -q tests/test_project_control.py tests/test_project_input.py tests/test_project_overview.py tests/test_project_slots.py tests/test_project_team.py tests/test_project_review.py tests/test_conversation.py tests/test_pin_codex.py tests/test_codex_execution.py
```

GitHub bekräftade PR som MERGED med rätt SHA. Efter publicering passerade 11 tester med `uv run --locked pytest -q tests/test_project_control.py tests/test_project_overview.py tests/test_project_input.py`.

Alla tre tasks är Done. TeamPlayers epicstatus och beskrivning är uppdaterade och återlästa. Nästa kandidat är F-81.
