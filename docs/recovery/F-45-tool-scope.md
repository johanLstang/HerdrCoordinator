# F45-r1 launch-r3: konkret scope för det godkända provuppdraget

Det befintliga användaruppdraget att köra F45-provet omfattar denna separata provrevision i `hc-f45-r1`, högst två
registrerade Workers, under verifierad utförare blitterbot@gmail.com.

Repositories:

- `/home/stang/Documents/Projects/HerdrTests`
- `/home/stang/.local/state/herdr-coordinator/tests/F45/r1/preflight/repo`

TeamPlayer-skrivningar gäller PROV-epic `f60ba916-6242-402d-ac56-359a5a270580`
och dess fyra redan skapade tasks i HerdrCoordinator. Worker-brokern committar
egen verifierad task. Integration granskar och mergear Task → test-Epic.
Coordinator granskar och levererar test-Epic → lokal HerdrTests-main.
Originalservices kontrollerar ägarskap, roller, aktuella SHA och varje resurs.
Runtime-/recoveryverktyg avser registrerade provresurser och bevarar historik.

## Worker

`worker_workspace`, `worker_commit`.

## Integration

`runtime_status`, `policy_check`, `integration_overview`, `task_schedule`,
`task_get_next`, `task_start`, `task_review_request`, `task_request_changes`,
`task_approve`, `task_merge`, `task_park_blocked`, `task_block_review`,
`resume_task`, `worker_resume`, `epic_complete`, `set_task_status`.

## Coordinator

`coordinator_overview`, `epic_claim_next`, `coordinator_review_context`,
`coordinator_review_read`, `coordinator_review_submit`, `coordinator_epic_deliver`.

Varje process får endast sin rollkatalog. Operatörens underlag för befintligt användaruppdrag kopplas till exakt privat
`revisions/r3/tool-scope.json` genom SHA-256. Inga globala toolgrants skrivs.
De redan uppmätta filsystem-/nätverksgränserna gäller fortsatt och mäts igen.
Detta är nödvändig rollavgränsad verktygsåtkomst för provet; native-grind, review, Git-leverans,
avbrottsmatris och operatörens slutliga Pi-omstart kräver fortfarande sina faktiska
kontroller. Godkännandet räknas inte som att någon task eller F45-acceptans är klar.
