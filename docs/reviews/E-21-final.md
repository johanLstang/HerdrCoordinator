# E-21 · Slutverifiering

[PR #21](https://github.com/johanLstang/HerdrCoordinator/pull/21) · `caeb19e05f2f0d5648a51372b98bddaf5acfe3a8` på main · 2026-12-16.

Coordinator granskade `59d5d93a792f4401b68563d08b33c41e91f1934e` mot `667f85dd168aab293a9260bf5790b50721250a9f`. GitHub visade en konfliktfri PR. Integration och Coordinator använde GitAdapter med manuellt verifierade utvecklingsworktrees, separata SHA-kontroller och --no-ff. Inga produktkörningar konstruerades för dessa operationer. Slutmerge och verifiering gjordes i ren klon för att bevara lokalt arbete.

- A1. [Avbrottsprov](../runtime/F-82.md) med separat OpenSSH-anslutning och omstart av Herdr. [Operatörens Pi-omstart](../runtime/F-83.md) återgav en ägare och fyra originaltrådar, varav tre Workers. Två extra startförsök behöll samma processer.
- A2. [Avstämning](../runtime/F-81.md) stoppar vid avvikande identitet och ändrat Git-läge. Utkast, öppen fråga, två rapporter och beslutslogg bevarades. Två oanvända Codex-trådar kunde i ett separat prov inte bekräftas efter omstart. Teamet stannade i TEAM_PARTIAL utan ersättningstrådar.
- A3. V1:s schema 3 och 8 tabeller kontrollerades på en separat kopia med återgång via v1.0.0. V1-originalets kontrollsumma var oförändrad. Projektminnet i V2 verifierades efter återläsning i samma repo. Avbrottsproven använde verklig Herdr, Codex, Git och SQLite på Pi, med lokala provadaptrar för planförslag, TeamPlayer och PR. E-22 omfattar det externa användarprovet.

F-81, F-82 och F-83 hade respektive 66, 87 och 71 godkända tester före och efter taskmerge. Följande kontroller passerade på både epic och slutmerge med 103 godkända tester per körning. HERDR_REAL_CODEX_BINARY pekade på privat Codex 0.174.0.

```sh
uv run --locked ruff check .
uv build --offline
uv run --locked herdr-coordinator --config herdr.example.toml --check
uv run --locked pytest -q tests/test_project_inventory.py tests/test_project_upgrade.py tests/test_project_recovery.py tests/test_project_integration.py tests/test_plan_cards.py tests/test_project_team.py tests/test_project_host.py tests/test_project_input.py tests/test_codex_execution.py tests/test_pin_codex.py
```

GitHub bekräftade PR som MERGED med rätt SHA. Efter publicering passerade 27 tester med `uv run --locked pytest -q tests/test_project_upgrade.py tests/test_project_team.py`. Alla tre tasks är Done. TeamPlayers epicstatus och beskrivning är uppdaterade och återlästa.
