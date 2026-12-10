# E-12 – slutgranskning och main-integration

Coordinator granskade [PR #12](https://github.com/johanLstang/HerdrCoordinator/pull/12) på `535e8669017af0af0e9bc1a1eaf9c9a368088db1` mot main `506d6eb8340838797c7e6b25883ae7c6ff51fde5`. SHA-256 för den samlade binära diffen var `a81d5469dbca9c0a73181ae92b9861dd12286cc6c2e02c628d2da1948063f725`. Alla fem tasks var Done och deras verifierade taskmerges fanns på den granskade epicbranchen.

| Acceptans | Verifiering |
| --- | --- |
| E-12.A1 | Konkurrerande processägare, utgången ägartoken, granskade SHA och ändring precis vid Git-transaktionen verifierades med verkliga processer, Git och SQLite. |
| E-12.A2 | Tidsgränser och läsbudgetar gav spårbar diagnos. Tappade svar avstämdes före ny skrivning och redan genomförd merge eller boardstatus återanvändes. |
| E-12.A3 | Projektavgränsad audit visade 54 beslut från R5. En ny controllerprocess efter praktisk restore återfann tre tasks och slutförde mainleverans med bevarade commits och lokalt arbete. |

Slutreview omfattade Git-hokens paketering och refkontroller, låsordning och processägande, SQLite-transaktioner, TeamPlayers versionsvillkor, rollscope, filtrering av export och gränsen mellan sparad referens och extern process. SQLite-schemat är fortsatt 3 och beroendelåset är oförändrat. Runbooken kräver kontrollstopp, separat credentialförvaring och avstämning före återupptagning. Den redovisar begränsningarna för delade repositories och externa resurser.

På PR-commiten passerade 73 fall i den samlade riskmatrisen, låst Ruff-kontroll, offlinebygge och CLI-konfigurationskontroll. Wheelens Pythonfiler, rollprompter och körbara referenshook jämfördes med källan. Källpaketet innehöll snapshotskriptet. [F-49:s verifiering](F-49.md) och [F-50:s riskmatris med nativeunderlag](F-50.md).

**APPROVED** för det angivna commitparet. Coordinator använder ett separat rent main-checkout och GitAdapter under repositorylås enligt utvecklingsbootstrapen.

## Resultat på main

GitHub registrerade [PR #12](https://github.com/johanLstang/HerdrCoordinator/pull/12) som mergad i `da7e0538ec11d704191f97991a615203b1bcdc0a`. GitAdapters operations-ID var `9ba13f2d-5c88-4f29-aff8-e3a023f33a0f`. Coordinator kontrollerade mergecommitens båda föräldrar och det levererade filträdet.

På mergecommiten passerade alla 14 slutprov på 76,71 sekunder. Ruff, bygge av källpaket och wheel, paketkontroll och CLI-konfigurationskontroll passerade igen. Auditexporten från en kopia av R5 gav 54 beslut och fyra taskgranskningar. En separat kontroll återställde sex worktree-arkiv från F-45 och stämde av fem brancher och 25 externa referenser. De tio kontrollerna från den tidigare Pi-omstarten var godkända.

Det nya leveransprovet använde Git, SQLite och separata Linuxprocesser på Pi:n. Herdr och TeamPlayer gav simulerade svar i detta prov. De verkliga sessionerna och omstarten redovisas i tidigare F-41- och F-45-underlag. [Instruktioner för drift och återställning](../recovery/F-50-drift.md).

Efter slutproven återlästes TeamPlayer. E-12 hade status Done och version 16 efter synk av beskrivningen. Alla 12 leveransepics och 50 tasks var Done. Alla 50 tasks var tilldelade blitterbot@gmail.com.

## Testkommandon

Epicens 73 prov

```bash
uv run --locked pytest -q \
  tests/test_offline_delivery.py tests/test_audit.py tests/test_f33_timeline.py \
  tests/test_coordinator_delivery_project.py tests/test_f41_native_composition.py \
  tests/test_session_recovery.py::test_live_restart_same_resources_monitors_native_turns_without_start_or_prompt \
  tests/test_session_recovery.py::test_missing_reference_attention_mirrors_board_and_retains_slot_until_restored \
  tests/test_operation_recovery.py::test_changed_resource_stops_recovery_without_more_effects \
  tests/test_operation_recovery.py::test_unknown_history_write_is_read_back_without_duplicate_or_overwriting_manual_decision \
  tests/test_process_ownership.py tests/test_deadlines.py \
  tests/test_git_integration.py::test_external_change_at_git_dispatch_preserves_work_and_intent \
  tests/test_git_integration.py::test_external_commit_after_ref_update_preserves_merge_for_reconciliation \
  tests/test_task_scheduler.py::test_stale_approval_requeues_unchanged_task_requires_new_actual_review \
  tests/test_teamplayer_sync.py::test_sync_deadline_after_remote_write_observes_version_without_duplicate \
  tests/test_epic_integration.py::test_expired_repository_ownership_cannot_authorize_main_delivery
```

De 14 slutproven på main

```bash
uv run --locked pytest -q tests/test_offline_delivery.py tests/test_audit.py \
  tests/test_startup.py::test_service_starts_and_stops_on_sigterm \
  tests/test_session_recovery.py::test_live_restart_same_resources_monitors_native_turns_without_start_or_prompt \
  tests/test_process_ownership.py::test_competing_run_ids_get_one_durable_owner \
  tests/test_process_ownership.py::test_inflight_git_retains_repository_lock_after_controller_death \
  tests/test_git_integration.py::test_external_change_at_git_dispatch_preserves_work_and_intent \
  tests/test_git_integration.py::test_external_commit_after_ref_update_preserves_merge_for_reconciliation \
  tests/test_teamplayer_sync.py::test_sync_deadline_after_remote_write_observes_version_without_duplicate
```
