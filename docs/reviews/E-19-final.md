# E-19 · Slutverifiering

[PR #19](https://github.com/johanLstang/HerdrCoordinator/pull/19) · `e02f9dfaa7669a580fc29457d1c53a576ef4156f` på main · 2026-12-16.

Coordinator granskade `275095ac95f0bc1b6e652ba80fad506f7c0f684b` mot `cfba96e3b7468b13cc169f4bfb31915ebf378df2`. GitHub visade en konfliktfri PR. Integration och Coordinator använde GitAdapter med manuellt verifierade utvecklingsworktrees, separata SHA-kontroller och --no-ff. Inga produktkörningar konstruerades för dessa operationer. Slutmerge och verifiering gjordes i ren klon för att bevara lokalt arbete.

- A1. [Prov D](../runtime/F-76.md) med tre samtidiga Codex Workers i Herdr. D väntade på A:s reservation av pending.py. Separat klon på Pi med simulerade kort och PR.
- A2. Tre konkurrerande processer, återöppnad SQLite och avbrott vid reservation. Granskat schema 7, unika ägare, arbetsplatser och exklusiv körning för äldre planer.
- A3. [Fyra leveranser](../runtime/F-77.md) med 23,03 s gemensamt Worker-intervall. Seriell integration och ny review efter basbyte. D fick bas 0e913f6f efter C. Felprov för nekad utökning, namnbyte, fördröjd inaktivitet, gammal anslutning och avbrott vid synk kördes separat.

135 tester godkända på F-77 och på taskmergen. På epic och slutmerge passerade följande kommandon med exitkod 0, inklusive 81 tester per körning med HERDR_REAL_CODEX_BINARY satt till den avgränsade provversionen.

```sh
uv run --locked ruff check .
uv build --offline 2>&1 |tail -4
uv run --locked herdr-coordinator --config herdr.example.toml --check
uv run --locked pytest -q tests/test_project_resources.py tests/test_project_batch.py tests/test_project_parallel.py tests/test_project_slots.py tests/test_assignment_authority.py tests/test_conversation.py tests/test_pin_codex.py tests/test_codex_execution.py
```

Efter publicering passerade 53 tester med `uv run --locked pytest -q tests/test_project_slots.py tests/test_project_resources.py tests/test_assignment_authority.py`. GitHub bekräftade PR som MERGED med rätt SHA.

Alla tre tasks är Done. TeamPlayers epicstatus och beskrivning är uppdaterade och återlästa. Nästa kandidat är F-78.
