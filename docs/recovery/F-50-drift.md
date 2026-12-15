# Drift och återställning på Pi

Se [V1 på Linux](V1.md) för privat Codex-installation, Worker-start och regressionsprov.

## Installation och start

Kör kommandona från en versionslåst HerdrCoordinator-checkout under driftkontot. Registrera källcommit, Git-version, Herdr- och Codex-version, Python och uv inför en uppgradering. Håll källkod/virtuell miljö, behörighetsfiler och backupvalv utanför projektets driftdata. Ge driftkontot en privat katalog som innehåller just det hanterade Git-repot (inklusive `.git`), dess worktrees och SQLite. Alla sökvägar i en registrerad körning ska vara beständiga över omstart.

```bash
uv sync --locked
uv run --locked herdr-coordinator --config "$operator_config" --check
uv run --locked herdr-coordinator --config "$operator_config"
```

Sätt `operator_config` till projektets verkliga TOML-fil. Grundprocessen initierar SQLite och skriver `service.ready` till stderr. Ctrl+C eller SIGTERM till just processen ger `service.stopped`. MCP över stdio startas av den betrodda värden med `--mcp --principal "$principal_file"`; tillgängliga verktyg följer den registrerade rollen. Automatisk körning kräver även den projektbundna kompositionen med Coordinator, Integration, TeamPlayer och originalregistrerade Herdr/Codex-observatörer. Grundprocessen ensam startar inga Workers. Använd redan vald Herdr-server när terminalen kör i Herdr. En ny SSH-anslutning kan visa samma befintliga paneler. [Registrering och claim](../coordinator/F-38-claim.md) och [startavstämning](F-42-startup.md).

## Kontrollerat stopp och uppgradering

1. Stoppa nya claims och schemaläggning i projektets styrande session. Läs `coordinator_overview`, `integration_overview` och väntande operationer inom respektive scope. Spara run-ID, session-ID, branch, worktree och senast verifierade SHA. Slutför eller stäm av en pågående Git-/boardskrivning före underhåll.
2. Låt aktiva Workers lämna rapport eller parkeras genom registrerad livscykel. Kontrollera faktiskt inaktiv process före slotrelease. Bevara blockerare och obesvarad input. Parkera vid behov Integration och Coordinator och kontrollera sista bekräftelsen. Stoppa sedan berörd controller. Kontrollera att varken en annan controller, GitKraken, en aktiv Worker eller en annan session skriver i de berörda katalogerna. Att stänga en SSH-terminal är inte ett kontrollstopp.
3. Ta och verifiera en backup enligt nedan. Spara också den versionerade konfigurationen, låsfilen och uppgift om hur credentials och externa profiler återställs från deras ordinarie hemlighetsförvaring.
4. Installera nästa verifierade release i egen checkout/miljö. Kör `uv sync --locked` och `--check` där. Prova schemainitiering/uppgradering på en **kopia** av databasen. Nuvarande schema är 3. Okänt eller ofullständigt schema ger stopp. Bevara originalet vid fel. [Schema- och startregler](../../README.md).
5. Starta med ursprunglig konfiguration och gör läsande avstämning innan nya arbeten tillåts. För rollback efter ett schema- eller datafel, stoppa skrivarna igen och återställ föregående release tillsammans med dess verifierade backup.

## Ta en konsistent backup

`data_root` ska vara en dedikerad katalog för det hanterade projektet. `backup_dir` är ett **nytt** namn i ett privat befintligt valv på en separat, skyddad lagringsplats. Värden för credentials, autentiseringsfiler, promptloggar utanför state och hemkatalogen hör inte hemma i denna katalog. Själva SQLite-backupen kan innehålla privat ärende- och sessionstext.

```bash
umask 077
uv run --locked python scripts/offline_snapshot.py save "$backup_dir" "$data_root" "$operator_config"
uv run --locked python scripts/offline_snapshot.py verify "$backup_dir"
sha256sum "$backup_dir/manifest.json"
```

Spara manifestets kontrollsumma separat i driftprotokollet. Håll därefter en privat kopia på annan lagring. Skriptet binder backupen till den ursprungliga absoluta katalogen och kontrollerar att Git-repots gemensamma metadata och samtliga registrerade worktrees finns i dataträdet. Det bevarar filinnehåll, rättigheter och interna relativa symlänkar, även ocommittade och ignorerade filer. Kontroller görs före och efter kopieringen. SQLite tar ett skrivlås under kopieringen och dess backup-API tar med committade WAL-sidor. Backupen innehåller en fristående databas med kontrollerad integritet och främmande nycklar. Ursprungligt WAL-läge återställs vid restore.

För ett delat repo, extern Git-objektlagring, arbetsytor på andra volymer eller externa länkar behövs en samordnad filsystemsbackup som omfattar samtliga sådana resurser vid samma kontrollstopp. Backupverktyget avvisar dessa fall när det upptäcker dem. Det är avsett för vanlig lokal Linux-lagring under samma driftkonto. En Git-bundle ensam innehåller varken ocommittat arbete, worktree-registreringar, lokal ägarkonfiguration eller SQLite. Backup av körningens referenser omfattar inte Herdr-processer, Codex-historik eller TeamPlayers serverdata.

## Återställ och avgör vad som får starta

1. Stoppa berörda skrivare. Kontrollera manifestets kontrollsumma mot den separata kopian och kör `verify`. Bevara den nuvarande driftkatalogen med eget namn innan återställning. Undersök eventuella nyare commits eller ocommittade filer där. Restore kräver att den ursprungliga platsen är ledig.
2. Kör från den betrodda källcheckouten. Kopian verifieras i en separat stagingkatalog före publicering. Använd samma driftkonto och absoluta sökvägar.

```bash
uv run --locked python scripts/offline_snapshot.py restore "$backup_dir" "$data_root"
uv run --locked herdr-coordinator --config "$operator_config" --check
git -C "$managed_repo" fsck --connectivity-only
git -C "$managed_repo" worktree list --porcelain
uv run --locked herdr-coordinator --config "$operator_config" --audit-export "$project_id" "$epic_run_id"
```

3. Återanslut ursprungliga, betrodda profiler och credentials från separat lagring. Kontrollera task-/epicbranch, HEAD och de två föräldrarna till genomförda merges. Jämför run, ägarskap, session, worktree och reservation med respektive originalregistrering. Läs boarden med aktuell version. Vid tappad kvittens används samma operationsnyckel och faktisk utgång kontrolleras före nästa steg. [Git-drift](F-48-git-och-samtidighet.md) och [okända utfall](F-47-tidsgranser.md).
4. Läs startup-reconciliation med de ursprungliga observatörerna. När session, worktree, board eller process är okänd, behåll Attention och befintlig slot tills inaktivitet har bekräftats. Dokumentera run-ID, observerad avvikelse och nästa ansvariga åtgärd. Varken en sparad sessionsträng eller ett SSH-återinträde bevisar att agenten lever. När alla förvillkor är styrkta kan samma session återupptas och väntande delsteg avklaras. [Sessionsåterställning](F-43-sessions.md) och [operationsåterställning](F-44-operations.md).

## Retention och övning

På Pi:n gäller sju dagar för temporära sanerade diagnostikexporter. Behåll senaste verifierade återställningspunkt och nödvändiga bevis för aktiva runs, review och incidenter. Pröva en ny backup före gallring av en äldre. Projektägaren beslutar separat om långsiktig backupretention och extern lagring. [Auditexport](F-49-audit.md).

Kör `uv run --locked pytest -q tests/test_offline_delivery.py` i en testcheckout. Provet levererar tre tasks, parkerar och återupptar en Worker, skickar en korrigering, tar backup, återställer till samma sökvägar och slutför den granskade mergen på lokal test-main. Ett separat fall läser committade data som fortfarande ligger i WAL. Verkliga Herdr-, Codex-, SSH- och värdavbrott på Pi:n har egna registrerade underlag. [E-11:s avbrottsprov](F-45-r5.md).
