# E-13 slutförd 2026-12-15

[PR #13](https://github.com/johanLstang/HerdrCoordinator/pull/13) mergades till `725d71671d15c4f3d9765aacf35e325d74482190`. [v1.0.0](https://github.com/johanLstang/HerdrCoordinator/releases/tag/v1.0.0) pekar på exakt den verifierade mergecommiten. Den efterföljande dokumentationscommiten på main stänger backloggen. TeamPlayer bekräftade Done för F-51–F-59 och Done samt uppdaterad beskrivning för E-13, version 13.

## Slutreview

Coordinator granskade `17f44a426b8df92283661a773babf5bd69d964f5` mot `5aa08a25116f60ce6e97bfbc1adae88c6c9c15dc`. GitHub visade en konfliktfri PR. Integration och Coordinator använde GitAdapter med verifierade paths, brancher, rena arbetsytor, bas, diff och två mergeföräldrar enligt undantaget för manuell bootstrap i AGENTS.md. Ingen utvecklingsyta registrerades som produkt-run. Main-merge gjordes i ren klon och dess Git-träd var identiskt med det granskade epic-trädet.

- A1. [MANUAL-01](MANUAL-01.md) följdes upp med separat Codex-installation, mountkontroller, väntan på startkvittens utanför Git-låset och separat redovisning av bevakningar. Samma roll-, sessions- och slotkrav gäller efter väntan. Ingen schemamigrering eller nytt paketberoende. Ingen extern pilot startades om.
- A2. [Arkiv och städning](E-13-arkiv.md) verifierades genom återläsning. 30 historiska prov-epics är märkta. Inga provkort fick konstruerad Done. 62 redan integrerade arbetsytor med lokala brancher avvecklades. Källpaketets filer jämfördes med Git. Inga privata arkiv medföljer releasen.
- A3. [Drift, regression och återgång](../recovery/V1.md) beskriver 1 297 godkända fall efter omprov. F-59 lade till ett versionstest. Alla 12 MCP-fall passerade. Samma 38 slutprov passerade på epic och main med verklig Linux-sandbox, lokala Git-/SQLite-operationer och simulerade externa adaptrar i leveransprovet. Den verifierade wheel-filen installerades isolerat med låsta beroenden. En separat klon från v1.bundle gav rätt tagg och klarade Git-kontrollen.

## Slutkontroller

Följande kördes på Pi med HERDR_REAL_CODEX_BINARY satt till den privata ARM64-binären 0.174.0. Samtliga kommandon avslutades med exitkod 0.

```bash
uv run --locked ruff check .
uv build --offline
uv run --locked herdr-coordinator --config herdr.example.toml --check
uv run --locked pytest -q tests/test_pin_codex.py tests/test_codex_execution.py \
  tests/test_execution_stop_image.py tests/test_mcp.py tests/test_audit.py \
  tests/test_worker_commit.py::test_early_commit_waits_for_integration_without_creating_an_intent \
  'tests/test_operation_recovery.py::test_task_delivery_recovers_actual_merge_only_missing_steps_and_bound_tests[unknown-test]' \
  tests/test_offline_delivery.py
```

Hämtade releasefiler kontrollerades med `sha256sum -c SHA256SUMS`.

| Fil | SHA-256 |
| --- | --- |
| herdr_coordinator-1.0.0-py3-none-any.whl | `b3368cfcff69c5ce582cb6a0185dd523428a73283ce65cc88d10688e396e420a` |
| herdr_coordinator-1.0.0.tar.gz | `da96f3dbcbacf6a2b85a3e6d2be67d18a54fc66e07bfe9cecaf089201c6f584a` |
