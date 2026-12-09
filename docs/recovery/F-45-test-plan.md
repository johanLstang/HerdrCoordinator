# F45 provplan och extern förutsättning X-03

**Utfall 2026-12-04.** Pi-omstarten är verifierad 2026-12-04. Alla tio datakontroller passerade. Fem tasks och två epics matchade TeamPlayers sparade status och version. Taskägarna stämde. F45 är Blocked32 (Attention) på terminalbindningen. E11 är Active26. [Provresultat](F-45-host-result.json).

Tidigare provanteckningar följer nedan.

**Aktuellt läge:** F45 NeedsInput30/User105 → Attention inför manuell värdomstart; E11 Active25/egenacceptans2/3. Nytt R2 har A/B/C verifierat Done, D PARKED och sparat användarvärde7. Controller-SIGTERM, Integration-Codex exit/resume och Coordinatorns icke terminala park/resume PASS. Herdr-omstarten gav verklig Attention eftersom terminal-ID byts; originaldata är bevarade och automatisk fortsättning är inte verifierad. [R2-resultat](F-45-r2.md), [Herdr-utfall](F-45-herdr-result.json) och [värdomstartsplan](F-45-host-reboot.md). F45-acceptans0/3. Äldre lägen nedan är daterad historik.

**Förberedelseläge 2026-12-03:** F45 InProgress7/User105, lokal Active, task/e11-f45. Användaren har valt denna Pi och begärt testrepo/projekt. Den separata Git-fixturen och en märkt provepic med fyra tilldelade tasks är skapade/verifierade. Native runtime, avbrottsprov och omstart har inte startats; F45-acceptans0/3. E11 förblir Active/egenacceptans2/3.

## Vald miljö och förberedelse

Målmaskin: denna Pi. X-03:s val av värd är klart; isolerad provmiljö, backup och efterinsamling förbereds före avbrotten. Verklig omstart görs som sista kontrollerade steg efter säkrad kontrollpunkt och operatörens sparade övriga arbete. Inget omstartskommando har körts.

Testprojektet ska bestå av ett eget återanvändbart Git-repository, namn `HerdrTests`, remote https://github.com/johanLstang/HerdrTests.git, med en liten Python-fixture och oberoende tester. Det får en egen beständig SQLite-fil och logg-/backupkatalog under användarens hemkatalog samt en egen namngiven Herdr-instans. Provresurser får inga påhittade runtime-ID:n; dessa skapas och registreras av produktservices vid faktisk start.

TeamPlayer använder en tydligt märkt `PROV F45-<försök>`-epic i befintliga HerdrCoordinator-projektet. Ingående provtasks tilldelas blitterbot@gmail.com. Ett nytt TeamPlayer-projekt behöver inte skapas manuellt. Provobjekten är separata från produktbackloggens F01–F50 och skapade som PROV F45-r1, Pending. Nya oberoende prov får egna försöksidentiteter; recovery inom ett prov behåller originalrun, session, worktree och operationsnycklar.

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

## Förberedda resurser och nästa steg

- Git: [HerdrTests](https://github.com/johanLstang/HerdrTests), lokal `/home/stang/Documents/Projects/HerdrTests`, seed `fe8a3a15eaa1c74289475e136bfeef987debce45` pushad/återläst på main. Den lokala tidigare namnvarianten flyttades före någon runtime-registrering; gamla inställningar/manifest är bevarade privat.
- Egen beständig state: `/home/stang/.local/state/herdr-coordinator/tests/F45/r1`. SQLite-schema och inställningar verifierade med noll runs/events/operationer/slots. Loggar, Git-bundle/SQLite-backup och90 frysta källpins finns. En aktiv Herdr-instans eller kompletta startprofiler påstås inte finnas ännu.
- TeamPlayer-provepic `f60ba916-6242-402d-ac56-359a5a270580`: fyra Pending-tasks A/B/C/D tilldelade och återlästa User105. C beror på A/B. D kräver explicit operatorbeslut via den vanliga inputtjänsten även om fixturens oberoende oracle innehåller förväntat värde.
- Baseline: ett faktiskt test PASS. Den oberoende acceptanssviten verifierades med sex fall mot en separat temporär referens och avvisade fel retention respektive saknad NFC. Dessa tillfälliga implementationer raderades; det riktiga testrepot innehåller avsiktligt inga tasklösningar. Detta är inte bevis för recovery eller levererade provtasks.

[Förberedelsekvitto](F-45-preparation.json). Nästa etapp är skyddade runtime-/MCP-startprofiler och beständig före-/efterinsamling, därefter avgränsad native baslinjekörning och avbrottsmatris. Förberedelsebackupen är inte en återstartskontrollpunkt för aktiva agenter. Ingen F45-acceptans markeras före faktiska prov.

Status och beskrivningar återlästa efter förberedelsen: F45 InProgress7/User105 och E11 Active15/egenacceptans2/3. Provepic och alla fyra provtasks är Pending. Detta är delresultat i F45; ingen task→epic-leverans eller F45-Done påstås.


## Native runner 2026-12-03 — faktisk dialog väntar

[Runner/runbook](F-45-runner.md) och [delresultat](F-45-native-progress.json) redovisar commit4a1e148, fryst implementation och privat före-/efterrecorder. OS-gränser mot faktisk Codex0.172.0 PASS,5 recorderfall samt8 kombinerade kompositionsfall PASS. Egen hc-f45-r1 kör server0.9.5; gemensam server lämnad orörd. Ingen avbrottstyp är ännu utförd.

Separat originalpreflight har startat en native-agent, som visar Trust this folder för preflight/repo. Inget uppdrag har levererats. Dialogen är läst via agent get/visible; användaren ombeds besluta innan Trust and continue väljs enligt installerad herdr --skill. Taskrun252a82df/slot1 och startoperatione8c64054 sparas och återanvänds. F45 NeedsApproval9/Attention; E11 Active16; provboard fortsatt Pending. Native brokercommit/stopp, Coordinator-ACK, gate och hela avbrottsmatrisen återstår;0/3 acceptans.


## Repositorybeslut genomfört; separat hookreview

Användaren godkände båda angivna testrepon: “They are both approved”. Faktisk
foldertrust vald och samma preflight/start återanvänd. Ingen ny agent/run/slot
eller omsänd assignment. Native Worker implementerade answer.py och dess test;
oberoende bwrap-unittest1 PASS på de bevarade ocommittade filerna.

Nästa faktiska startuphinder är den ändrade Herdr SessionStart-hooken:
`bash '/home/stang/.codex/herdr-agent-state.sh' session`, source User config,
~/.codex/hooks.json. Scriptet har granskats och rapporterar verklig session-ID
från Codex-event till lokal HERDR_SOCKET_PATH. Hooken är fortfarande untrusted;
exakt godkännande har efterfrågats separat eftersom det är en user-level Codex
hooktrust, inte repositorytrust. Ingen annan hook har aktiverats eller ändrats.

Utan denna native sessionsrapport saknar Herdr verifierad sessionbindning.
Commitbroker nekar korrekt WORKER_COMMIT_ASSIGNMENT_UNVERIFIED. Worker har
avslutat med BLOCKED och behållit arbete/session. Read-only CodexAdapter kan läsa
den verkliga originaltråden och verifiera exakt ACK före originaldeadline, men
SID skrivs inte manuellt till state och den observationen ersätter inte
Herdr-/process-/cwd-bindningen. Privat checkpoint preflight-registration-blocked,
native-tråd, ACK-observation, hook-script-SHA och isolerat test säkrar underlaget.

F45 NeedsApproval12/Attention, E11 Active17/egenacceptans2/3. Provboard Pending,
mainfixtur utan registrerade runs, ingen nativegrind/brokercommit/stopp eller
avbrottstyp/omstart. Nästa steg är operatörens kontroll av faktisk nativebindning
på samma originalsession efter hookbeslut, sedan observation av originalstart/ACK.
Att trust sparas bevisar inte att en redan förfluten SessionStart har körts om.
Inga senare beroenden väljs och acceptans är fortfarande0/3.

Hooktrust och SessionStart-källor har kontrollerats mot
[officiell Codex-dokumentation](https://learn.chatgpt.com/docs/hooks).


## Aktuell körning efter hookbeslut och korrigerad launcher

Faktisk hooktrust Trusted och original-SID/ACK återställd utan omsänd assignment.
Första launcherrevisionen visade därefter en verklig Codex-policynekning före
worker_commit: never kombinerat med tom skrivverktygskatalog. R1 är fysiskt stoppad
via originalservice, med arbete/session/journal bevarade. Den räknas inte som
framgång. R2 är förberedd men aldrig native-startad och bevarad oförändrad.

Korrigerad R3/8f44153 använder exakt rollavgränsad katalog inom det redan givna
användaruppdraget att köra F45; separat usergodkännande av24 namn påstås inte.
[Verktygsscope](F-45-tool-scope.md). Scope-hash och faktisk instruktion/basis/tid
registrerade privat. Inga globala toolgrants eller nya boardobjekt.

R3 native-preflight: brokercommit22d866bd5aaaf16306ba3a70cd08592235f1c3e9,
unittest1 PASS, clean worktree, fysisk STOPPED återläst. Verifieraren kontrollerar
faktisk native MCP-call, Git-förälder/markör, session, MCP-fingerprint och stopp.
OS-gränser mätta igen för alla roller/testprocess. Aktuell nativegrind PASS.
Riktiga Coordinator/Integration har registrerade ACK/SID/claims/activation och
Integration kör PROV F45-r1 enligt max två slots och beroenden. A faktisk
brokercommit41af5b1/test5/READY inför review, B startad. Root väntar på kontroll;
slutreview/mainleverans hålls tills verklig avbrottsmatris verifierats.

Beständiga R3-kontrollpunkter before-first-claim och baseline-workers-active har
read-only audit0 findings. F45 InProgress15/User105 och E11 Active18/egenacceptans2/3.
Detta är native baslinje, ingen godkänd avbrottsmatris; F45-acceptans0/3.
SSH-prereq: localhost hostkey jämförd mot lokal systempublickey, i separat privat
known_hosts. Befintlig BatchMode-auth ger Permission denied; inga keys,
authorized_keys eller globala known_hosts ändrade. Själva SSH-avbrottet återstår.


## Senaste underlag

[Nativefynd](F-45-native-findings.md) skiljer faktiska native-preflight/pipeline-resultat, rättade produktfel,54 riktade regressionsfall och operatörens oplanerade Integration-exit. Ursprungliga R3-filer/argv/journaler hotpatchas inte. Uppdaterad separat operatorpoll sparar verklig Attention och bevarar original-ID:n/slotar. Detta gör inte avbrottsmatrisen godkänd. F45 NeedsInput19/User105 och E11 Active19,0/3 acceptans.

## SSH-prov med användarens anslutning

Användaren bekräftade fungerande SSH från annan dator. F45 återupptogs
InProgress20. `tests/native_f45_ssh_probe.py` är en separat observationsrecorder;
en privat, SHA-bunden kopia och plan ligger under F45/r1. Den ändrar inte R3:s
konfiguration, frysta gateway, runtime eller autentiseringsinställningar.

1. Kör `~/.local/state/herdr-coordinator/tests/F45/r1/ssh-test` i ett interaktivt
   SSH-fönster. Recorder kräver faktisk TTY och kärnobserverad processkedja till
   rootägd sshd. När ARMED visas: svara `armed` och håll anslutningen öppen.
2. Operatören verifierar armningen och tar en färsk läsande kontrollpunkt innan
   användaren får instruktion att stänga enbart den egna SSH-anslutningen.
3. Återanslut till samma Pi och kör samma kommando med `--after`. Ny SSH-process,
   gammal process frånvarande, observerad HUP, samma boot och oförändrad plan
   krävs. Ctrl+C eller timeout ger avbrutet prov, inte framgång.
4. Operatören jämför oberoende SQLite/Git/arbetsfiler, run-/session-/slot-ID:n,
   Herdr och board. Transportmarkörer ensamma verifierar aldrig appresultatet.

Förberedelse:17 pytestfall PASS (10 negativa SSH-/identitets-/evidensfall och
7 befintliga checkpointfall), Ruff PASS. Faktiskt lokalt anrop utan SSH avvisades
INTERACTIVE_SSH_REQUIRED utan skapad armning. Privat kontrollpunkt
`ssh-01-pre-arm`: SQLite integrity ok, Git/bundle och namngiven Herdr-läsning
exit0, sex arbetsfilsarkiv utan osäkerhet. Detta är inte avbrottsbevis.

R3:s Integration-Attention är uttryckligt startläge. SSH-provet kan verifiera
att transportavbrottet bevarar detta läge; det verifierar inte en reparerad
native-pipeline. Uppdaterad nativekälla och full avbrottsmatris återstår.
F45-acceptans0/3; ingen Pi-omstart före separat färdig aktiv kontrollpunkt.

## SSH-försök01: tom signalmarkör och korrigerad recorder

Verklig armning verifierades med levande probe/SSH-process och checkpoint
`ssh-01-armed-before-disconnect`. Användaren stängde anslutningen och rapporterade
fel vid `--after`. Båda originalprocesserna är borta, samma boot består, men
`signal.json` är0 bytes. Ingen reconnectframgång eller godkänd SSH-acceptans
registreras. Originalkälla, plan och marker bevaras; inget fylls i efteråt.

Läsande eftercheckpoint `ssh-01-after-recorder-failure` och privat
`failed-observation.json` verifierar oförändrade databastabeller, Git-refs,
worktreeförteckning och arbetsfilsarkivhashar samt samma native agent-/session-/
pane-/terminal-ID:n och completion/state-change-räknare. Befintlig Integration-
Attention består. Detta styrker bevarat baslinjetillstånd, inte en komplett
lyckad avbrottsmatris.

En kontrollerad lokal barnprocess reproducerade tom slutmarkör vid upprepad HUP
mellan exklusiv filskapelse och skrivning i originalrecorder. Korrigeringen
blockerar upprepade terminalsignaler i avslutshanteraren och publicerar endast
färdigskriven/fsyncad JSON med atomisk exklusiv länkning. Felaktig JSON ger en
precis felkod.20 pytestfall PASS, inklusive verkliga upprepade OS-signaler under
flush i en isolerad barnprocess, flushfel utan publicerad markör och bevarad
befintlig evidens. Dessa kontroller är inte native SSH-acceptans.

Separat privat `ssh-probe-02.py`/`ssh-plan-02.json` använder nytt evidensmål
`ssh-evidence/ssh-02`. Oförändrad R3-konfiguration och originalgateway.
Wrappern `ssh-test` pekar nu på02; originalwrappern sparad som `ssh-test-01`.
Nytt försök börjar med samma kommando **utan `--after`** i direkt SSH-terminal,
sedan `armed` och ny operatörskontrollpunkt före frånkoppling. Ingen reboot.

## SSH-försök02 verifierat

Användarens verkliga ARMED verifierades före en färsk läsande kontrollpunkt
`ssh-02-armed-before-disconnect`. Därefter frånkoppling, observerad SIGHUP,
ursprunglig probe och SSH-process borta, ny kernelverifierad SSH-process och
RECONNECTED på samma boot. Rättad recorder02 gav komplett signalmarkör.

Eftercheckpoint `ssh-02-after-reconnect` jämfördes oberoende med föredata:

- SQLite integrity ok och samtliga databastabeller oförändrade, inklusive
  run-/session-/slot-ID:n, operationsjournaler, reviews och synkavsikter.
- Samma Git-refs/graf/worktrees och samma hash för alla sex arbetsfilsarkiv.
- Samma native agent-/session-/workspace-/pane-/terminal-ID:n, status och
  completion/state-change-räknare; ingen extra agentturn påstås eller observeras.
- Samma TeamPlayer-statusar/versioner och User105-tilldelning för F45 och alla
  fyra provtasks samt oförändrade båda epicstatusar/versioner vid jämförelsen.

Privat `ssh-evidence/ssh-02/verified-comparison.json` binder före-/efterfilerna
med SHA256. De ursprungliga observationsmarkörerna skrivs inte om till ett
appgodkännande. Avgränsat SSH-frånkopplings-/återanslutningsfall **PASS** med
uttryckligt befintligt Integration-Attention som baslinje. Det bevisar bevarat
arbete över SSH-avbrottet, inte reparerad pipeline eller genomförd recovery av
en död Herdr/Codex/host. F45-acceptans fortsatt0/3 och E11 Active/egenacceptans2/3.

Uppdaterat nativeomprov, övriga avbrott och faktisk slutlig maskinomstart
återstår. Provtask D:s retentionfråga har nu ställts till användaren med7 dagar
som föreslaget fixturvärde; inget svar eller sparat beslut fabriceras.

## Retentionbeslut mottaget, leverans hindrad av saknad Integration

Efter förklaringen att7 är ett ofarligt provvärde svarade användaren
“ok, kör på det”. Faktiskt beslut om7 dagar sparat privat med egen input-ID,
ursprunglig D-run/session/blocker och användarens ordagranna svar. Ingen ny
fråga om samma värde behövs. Svaret är inte review-/mergegodkännande.

Ordinarie `IntegrationControlService.call(..., resume_task, ...)` prövades mot
originalkompositionen. Resultat FORBIDDEN, separat läsande orsaksverifiering
INTEGRATION_RUNTIME_MISSING. Noll databasskrivningar och noll produktregistrerade
task_resume-operationer. Ingen direkt serviceanropväg användes för att kringgå
den saknade runtimebehörigheten. D:s ursprungliga Worker är fortsatt fysiskt
STOPPED/PARKED med samma session och ingen slot.

Prov-D flyttas administrativt från NeedsInput till Blocked: användarens input
finns, men är ännu inte levererad till produkten. Originalförsökets state och
argv/källpins bevaras; ingen ersättningssession eller godkänd återupptagning
fabriceras. [Beslut och utfall](F-45-retention-input.json).

Nästa tekniska åtgärd är ett separat nativeomprov med uppdaterad källa, tydligt
märkt som ett nytt försök. Det måste få egen state/run-/boardidentitet och
aktuell nativegrind; gamla R3-fynd och inputbeslutets faktiska provenance bevaras.
Aktiva gamla Workers måste först säkras genom original-livscykeln så att
Workergränsen hålls. Före-/efterprov och slutlig reboot återstår. F45/E11 Active,
F45-acceptans0/3. Användaren behöver inte ange retentionvärdet igen.

Privat `next-attempt-plan-after-r1.json` förbereder separat r2 med verifierad
oförändrad HerdrTests-mainseed och samma två godkända repositoryrötter. Det är
endast förberedelseplan: ingen ny runtimekonfiguration, inga nya boardobjekt eller
native-starter har skapats. Eftercheckpoint `retention-after-guard-denial`
bekräftar oförändrade databastabeller, refs och arbetsfilsarkiv mot före input.
