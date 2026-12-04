# F45 – verifierad Pi-omstart den 4 december 2026

Operatören startade om Pi:n och återanslöt. På samma maskin ändrades kernelns boot-ID.
SQLite-tabellerna, Git-referenserna, arbetsfilerna, de sex sessionsjournalerna och användarens sparade svar klarade jämförelsen med kontrollpunkten. Alla tio kontroller passerade.
Vid separat läsning av TeamPlayer stämde status och version för de sju berörda objekten och ägare för alla fem tasks. [Verifierat resultat](F-45-host-result.json).

Provservern var avstängd efter omstarten. Efter datainsamlingen startades enbart hc-f45-r2. Herdr återställde panel w2:p1, men med ännu ett nytt terminal-ID. Den sparade layouten från före omstarten saknade agentreferenser i alla sju paneler och servern rapporterade noll agenter efteråt. En läsande avstämning hittade samma hinder för Coordinator, Integration och D som före omstarten. Herdrs dokumentation beskriver hur layouten återställs och vilka sparade agentreferenser som krävs för native resume. [Herdr 0.9.5 om sessionsåterställning](https://raw.githubusercontent.com/herdrdev/herdr/v0.9.5/docs/next/website/src/content/docs/session-state.mdx).

## Godkänt beslut om terminalbyte

Det ursprungliga R2-kontraktet kräver att terminal-ID stämmer med ursprungsregistreringen. Efter en serveromstart kan samma panel innehålla ett nytt skal. Det gör att enbart panelnummer och sökväg inte räcker för att ge det skalet den tidigare agentens rättigheter.

Operatören godkände den 4 december 2026 att lägga till en särskild återställningsoperation för planerade avbrott. Före stoppet binder operatörstjänsten körningen till maskinen, den namngivna servern, ursprunglig panel, worktree, Codex-session, startprofil och ett verifierat stopp. Efter omstarten måste tjänsten verifiera dessa uppgifter, att panelen är ledig och att ingen annan agent äger sessionen. En beständig operationsnyckel och atomisk registrering av den verifierade nya terminalgenerationen skyddar mot dubbel start. Vid osäkerhet stannar körningen i Attention. Prova detta i en separat körning med föredata insamlade enligt det nya kontraktet och bevara R2 som belägg för det gamla beteendet.

## Verifiering av planerat terminalbyte den 4 december

Koden finns på `task/e11-f45` i commit `0fd9a16`. Operatören parkerar Coordinator genom ordinarie tjänst och anropar `prepare_terminal_restart` med parkeringens nyckel medan ursprungsterminalen finns kvar. För Integration och en parkerad Worker använder operatören `planned_terminal_restart` med den ursprungliga stoppnyckeln och `prepare=True`. SQLite sparar kontrollpunkten i stoppjournalen.

Efter serverstart kontrollerar operatören samma körning och stoppnyckel med `restore_terminal` respektive `planned_terminal_restart(..., prepare=False)`. Tjänsten kontrollerar även Git-HEAD, sessionens historik, maskin, faktisk serverprocess, skal och aktiva Codex-sessioner. En lyckad registrering sparar den nya terminalen atomiskt. Ordinarie resume använder sedan samma Codex-session. Vid okänt startutfall ska samma operationsnyckel läsas igen.

Fyra separata, lokala Coordinator-prov använde HerdrTests och var sin SQLite-databas. Provserverns namn är `hc-f45-terminal-probe` med motsvarande suffix för prov 2–4. Provernas journaler ligger under F45:s privata rot i `terminal-generation-probe*`.

| Prov | Observerat utfall |
| --- | --- |
| 1 · Codex 0.173.0 | Herdr-servern startades om. Session `01a24101-8ffe-7873-99b8-26ba48b7cf84` återupptogs på samma körning från `term_661cdeccaf1de1` till `term_661cdf4a2e2f91`. Ordinarie anslutningskontroll och slutstopp lyckades. Detta prov föregick slutversionens kontroll av ägarskap över servergränser. |
| 2 · versionsbyte under körning | Terminalbytet registrerades. Codex-starten avbröts med `Text file busy` när den installerade binären byttes. Journalen bevarade en enda väntande resume med `START_REQUESTED`; återläsning gav okänt utfall. |
| 3 · Codex 0.174.0 | Coordinator startade med verifierat ACK och parkerades. En annan Codex i `default`, panel `w3:p2`, saknade läsbart sessions-ID. Kontrollpunkten avvisades med `RESTORE_SESSION_OWNERSHIP_UNCERTAIN`. Den efterföljande omstarten stoppade provservern innan föredata kunde registreras. |
| 4 · Codex 0.174.0 | Faktisk omstart av hc-f45-terminal-probe-4. Samma Coordinator och Codex-session återupptogs på ny terminal. Upprepad restore och verifierat slutstopp passerade. |

På commit `0fd9a16` passerade 154 riktade tester på Pi:n (117,87 sekunder, exitkod 0). Fem av fallen kontrollerade sessionsidentitet på en annan server. Integration och Worker provades med temporär Git, SQLite och simulerad runtime. Kontrollkommandon från reporoten:

```sh
uv run --locked pytest -q tests/test_runtime_lifecycle.py tests/test_herdr_restart.py tests/test_coordinator_session.py tests/test_worker_slots.py tests/test_runtime_start.py tests/test_runtime_assignment.py tests/test_coordinator_runtime.py
uv run --locked ruff check .
uv build
```

Även Ruff och paketbygget passerade.

### Kvitto för prov 4

Operatörens verktygsprocess rapporterade `HERDR_ENV=1` och panel `w3:p1`. Herdrs sessionsrapport matchade den aktuella Codex-tråden. Prov 4 använde separat server och SQLite-databas. Prov 3 hade en verifierad parkering men saknade föredata när dess server stoppades.

| Observation | Resultat i prov 4 |
| --- | --- |
| Körning och ursprunglig session | `terminal-generation-probe-4`, `01a2412c-002a-7561-a1d7-f834d7edce8e` |
| Före omstart | Start bekräftad. Parkering `b7fb8eac-dfaf-4b11-8b84-13ea611ecdd9` var PARKED med föredata. Noll agenter, därefter serverstopp med exitkod 0. |
| Efter omstart | Panel `w2:p1` bytte från `term_661ce93c1438a2` till `term_661ce9887421f2`. Ordinarie resume och kontroll av anslutning verifierade den ursprungliga sessionen. |
| Upprepat återanrop | Samma nyckel gav samma run och session. En agent och en enda lyckad resumeoperation `de14a682-ac95-439b-b9f5-cbc9e5264a5b`. |
| Slutstopp | Första väntan på idle fick timeout. Efter exit-signalen var stoppet kortvarigt obekräftat. Återläsning med samma nyckel bekräftade STOPPED och noll agenter. Samtliga fyra journaloperationer var SUCCEEDED. Provservern stoppades med exitkod 0. |

Privat journal: `~/.local/state/herdr-coordinator/tests/F45/terminal-generation-probe-4/state.db`.
Nästa F45-prov omfattar Integration och Worker tillsammans med Coordinator, fortsatt arbete med det tidigare operatörssvaret 7 och verifiering av den samlade leveransen.

## Ursprunglig provplan och efterinsamling

Privat plan och föredata ligger i
`/home/stang/.local/state/herdr-coordinator/tests/F45/r2/host-reboot/plan.json`.
Den skyddade efterinsamlaren är `r2/after-reboot.py` relativt F45:s privata rot;
den körs av operatören med projektets `.venv/bin/python`. Samma boot avvisas innan
något efterarkiv skapas. Insamlaren gör inga start-, resume-, merge- eller
boardskrivningar; kontrollpunkten är observation, ingen recoveryauktoritet.

## Deklarerad baslinje

Coordinatorrun04682a60 och Integrationrun7659f87a är business ACTIVE men deras
Codex-processer är faktiskt stoppade. D-run c3254944 är PARKED/STOPPED utan slot.
A/B/C är Done med faktiska review/merge/test/stopp. Retention7 är sparad från
användarens tidigare beslut men inte levererad till R2-D. Native run/session-ID,
konfigurationer, stop-/park-/resumejournaler, reviews och Git bevaras.

Herdr0.9.5 har vid den riktiga serveromstarten ändrat terminal-ID. Produktens
kontroll nekar därför resume och normal recovery rapporterar Attention.
[Verkligt Herdr-resultat](F-45-herdr-result.json). Hostprovet börjar med detta
redovisade hinder: oförändrad Attention är inte lyckad pipeline-recovery.
F45.A1 och full acceptans markeras inte uppfyllda av enbart ändrat boot-ID.

## Efter återanslutning

1. Verifiera skyddad planscope, käll-/konfigurationshashar, samma maskinidentitet
   och faktiskt nytt kernelboot-ID. Samla read-only SQLite-backup/integrity,
   Gitbundle/refs/parents/worktrees/aktuella arbetsfilsarkiv, processbild och
   Herdr-status. Bevara resultat även om någon observation saknas.
2. Jämför samma runs, slots, sessions-ID, reviews, journaler, synkavsikter,
   ocommittade filer och sparad inputproveniens med föredata. Nya starter eller
   merger tillåts inte för att dölja förlorad state. Board återläses separat med
   status/version/ägare och skrivs inte om vid okänt utfall.
3. Läs faktiskt Herdr-läge. Om den namngivna testservern är nere får endast dess
   egen server startas; inga nya workspaces, terminaler eller sessioner tilldelas
   gamla runs. Bevarad Codex-historik verifieras separat från levande runtime.
4. Dokumentera utfallet för hostfallet och kvarvarande Herdr-kompatibilitet.
   En verifierad stödd återställningsväg krävs före originalpipeline/input7 och
   slutlig review/test-mainleverans. Manuell omskrivning av bindningar är ingen
   återställning. F45/E11 kan inte bli Done förrän återstående acceptans och
   verklig review/integration är genomförda.

Varken defaultservern eller andra projekt stoppas av testverktygen. Den manuella
Pi-omstarten avslutar däremot hela värdens processer, inklusive den här sessionen;
därför gör användaren det efter att eget arbete är sparat.
