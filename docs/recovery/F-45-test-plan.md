# F45 provplan och extern förutsättning X-03

**Planeringsläge 2026-12-03:** användaren har valt denna Pi, `raspberrypi`/aarch64. SSH och användarens systemd-session är aktiva vid faktisk läsande kontroll. Det tidigare inputbehovet om målmaskin är besvarat; TeamPlayer Pending5/User105 och lokal Planned återlästa. E11-beskrivningen är synkad/återläst Active14. F45 har fortfarande0/3 verifierad acceptans; denna planuppdatering startar inga prov eller implementationsarbete. F44 är Done8 och E11 förblir Active/egenacceptans2/3.

## Vald miljö och förberedelse

Målmaskin: denna Pi. X-03:s val av värd är klart; isolerad provmiljö, backup och efterinsamling förbereds före avbrotten. Verklig omstart görs som sista kontrollerade steg efter säkrad kontrollpunkt och operatörens sparade övriga arbete. Inget omstartskommando har körts.

Testprojektet ska bestå av ett eget återanvändbart Git-repository, planerat namn `HerdrCoordinator-Recovery-Test`, med en liten Python-fixture och oberoende tester. Det får en egen beständig SQLite-fil och logg-/backupkatalog under användarens hemkatalog samt en egen namngiven Herdr-instans. Provresurser får inga påhittade runtime-ID:n; dessa skapas och registreras av produktservices vid faktisk start.

TeamPlayer använder en tydligt märkt `PROV F45-<försök>`-epic i befintliga HerdrCoordinator-projektet. Ingående provtasks tilldelas blitterbot@gmail.com. Ett nytt TeamPlayer-projekt behöver inte skapas manuellt. Provobjekten är separata från produktbackloggens F01–F50 och ännu inte skapade. Nya oberoende prov får egna försöksidentiteter; recovery inom ett prov behåller originalrun, session, worktree och operationsnycklar.

Fixturen planeras med två oberoende enkla kodtasks, en task som beror på båda samt en avsiktlig inputväntan med ett i förväg bestämt ofarligt provsvar. Detta gör två Worker-slots, beroenden, review/merge, parkering och samma-session-resume observerbara utan en stor demoapplikation.

Operatörens praktiska uppgifter: spara övrigt arbete före avbrotten, ha möjlighet att ansluta till Pi:en efter omstart och utföra den slutliga omstarten när kontrollpunkten/insamlingen är förberedd. SSH är redan aktiv; inloggningsuppgifter ska inte skrivas i testkod eller boardtext. Testkod, konfiguration, provobjekt, föredata, kontrollpunkter och verifiering kan förberedas av Codex enligt F45:s vanliga taskprocess.

## Avgränsning när miljön är vald

Eget ofarligt testrepository, SQLite, skyddad originalkonfiguration, namngiven Herdr-server och separata User105-provtasks. Kod-/review-/mergeprober använder avgränsade testfiler. Befintliga projekt, sessions- och slotbevis adopteras inte och inga ersättningsworktrees skapas. Före varje avbrott sparas faktiska run-/session-/process-/slot-ID:n, branch/worktree/base/HEAD, reviewankare, originaloperationsnycklar och aktuell boardversion. Loggar och konsistent SQLite/Git-backup säkras utanför den process som stoppas.

## Avbrottsmatris

| Scenario | Kontrollerat avbrott | Faktiskt underlag efteråt |
| --- | --- | --- |
| Orchestrator | Stoppa den egna provcontrollern vid dokumenterad operationsgräns | Samma SQLite/runs/slots och originalsessioner, färsk monitoranslutning, ingen extra start/merge/prompt |
| SSH | Avsluta bara provets egen SSH-anslutning | Nativearbete/metadata finns kvar eller konkret Attention; återanslutning utan nytt uppdrag |
| Herdr | Starta om bara provets egen namngivna Herdr-instans | Verifierade originalresurser återfinns eller Attention; ingen adoption eller härledd inaktivitet |
| Codex | Terminera bara den registrerade provagentens verifierade processgrupp | Bevarad session/branch/worktree/arbete; fysisk förlust bekräftas, ingen ny Worker/slotrelease utan bevis |
| Målmaskin | Verklig omstart av vald isolerad värd efter säkrad föredata | Ändrat boot-ID/starttid och separat efterinsamling; beständiga filer/SQLite/Git/reviews/intent jämförs, korrekt fortsättning eller Attention |
| Saknad resurs | Flytta en avgränsad provresurs med säkrad originalkopia | Begriplig Attention med exakt resurs/åtgärd, inget ersättningsworktree, arbete/logghistorik bevarade |

Varje scenario ska ha startläge, exakt avbrottspunkt, förväntat återupptagande/Attention, verklig observation och konkret återställningssteg. Tillstånd och Kanban jämförs med faktiska Git-/runtimebevis; inga Done-markeringar enbart från en etikett. Task/mainmerges och okända synkutfall återanvänder originaljournaler; verifierat redan utfört steg upprepas inte.

## Återstart och insamling

Före målmaskinomstart förbereds på den valda värden en beständig efterinsamling och en tydlig återanslutningsväg. För- och efterboot-ID, tidsstämplar, SHA/föräldrar, SQLite-snapshot, sessionsmetadata, stop-/processbevis och boardstatus arkiveras. Om något inte kan bekräftas blir resultatet Attention med ansvarig operatör och nästa åtgärd; saknat Herdr-workspace eller session döljs inte med en ny run. Maskinomstart bokförs först efter verklig efterkontroll.

## Leveransgrind

F45.A1–A3 förblir omarkerade tills motsvarande faktiska prov finns. Därefter Worker READY_FOR_REVIEW → Integration-review av exakt task/epic → no-ff Task→E11 → eftertester → task Done. E11 får Done först efter samlad egenacceptans/slutreview, PR, mainmerge och slutverifiering. Inga senare beroende E12-tasks väljs medan F45/X-03 återstår.
