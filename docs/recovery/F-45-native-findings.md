# F45 nativefynd och återstående verifiering

**Utfall 2026-12-04.** Pi-omstarten är verifierad 2026-12-04. Alla tio datakontroller passerade. Fem tasks och två epics matchade TeamPlayers sparade status och version. Taskägarna stämde. F45 är Blocked32 (Attention) på terminalbindningen. E11 är Active26. [Provresultat](F-45-host-result.json).

Tidigare provanteckningar följer nedan.

## Aktuellt läge efter R2 och Herdr-omstart

F45 NeedsInput30/User105→Attention inför sista manuella Pi-omstarten; E11
Active25/egenacceptans2/3. [R2-resultat](F-45-r2.md): A/B/C faktiskt Done,
D PARKED/STOPPED utan slot, användarbeslut7 sparat utan inputleverans.
Controller-SIGTERM, Integration-Codex exit/resume och Coordinatorns icke terminala
park/resume PASS, inklusive verkliga nativeverktyg efter återupptagning.
[Herdr-omstart](F-45-herdr-result.json) gav korrekt Attention: terminal-ID byts,
exakt originalbindning nekar launch, arbete/reviews/sessioner/refs bevaras.
Ingen automatisk Herdr-återhämtning eller F45.A1 påstås. [Värdomstartsplan](F-45-host-reboot.md)
och föredata är färdiga; nytt boot-ID och databevarande verifieras efter användarens
omstart. Stödd verifierad terminalåterställning krävs före originalpipeline/input7/
slutreview. F45-acceptans0/3; ingen task-/epic-mainintegration ännu.

## Tidigare faktiska resultat (original R1 och revisioner)

Herdr-hooken är uttryckligen godkänd och Codex har visat Trusted. Båda
testrepositories är godkända. R1:s original-ACK/session återställdes genom riktig
native hookrapport utan omsänd assignment. R1 avslöjade sedan en felaktig
launcherinställning: never utan godkänd MCP-skrivkatalog. R1 stoppades genom
originalservice med bekräftad fysisk inaktivitet; arbete och historik behölls.
R2 är förberedd men aldrig native-startad. R3 använder det befintliga godkända
provuppdragets snäva rollkatalog och separata private konfigurationer.

R3:s verkliga preflight gav brokercommit `22d866b`, test PASS och fysisk STOPPED.
Nativegrinden kontrollerade verklig MCP-call, session, Git och aktuella OS-gränser.
Riktiga Coordinator/Integration registrerades och körde PROV-boarden. A/B är
reviewade, mergade och Done; C nådde review vid `948cfb1`; D är fysiskt PARKED
och dess slot är släppt, utan påhittad retention-input. Ingen mainleverans av
provepicen, F45-taskmerge, E11-mainmerge eller Pi-omstart har genomförts.

## Upptäckta produktfel och rättningar

1. SessionRecoveryService observerade Workers genom Integration-livscykeln.
   Separata readonly/write- och MCP-profiler gav RUNTIME_BINDING_UNVERIFIED.
   Recovery använder nu den ursprungliga betrodda TaskResumeService-livscykeln
   för Worker-observation. Store/settings/server/codex måste stämma, och vanliga
   exakta start-/MCP-/session-/processkontroller gäller fortsatt. Integration
   behåller sin egen livscykel. Fel server/profil/store/settings avvisas.
2. CodexAdapter hade ett1MiB-tak som blockerade den riktiga långa Integration-
   tråden. Taket är nu bounded8MiB, motsvarande befintlig journalgräns. Riktig
   stdio-verifiering accepterar2MiB, avvisar över8MiB och bevarar identitetskontroll.
3. teamplayer_connection maskerade konsumentfel som anslutningsfel. Den bevarar
   nu faktiska consumerfel efter transportstängning, medan anslutnings-/cleanupfel
   fortfarande saneras. Consumerfel som innehåller autentiseringsvärden saneras
   separat och tillskrivs inte nätverket.

Native rapportering räknar nu även findings i runs/operations. Tidigare
baseline-workers-active hade0 globala findings men var **DRIFT**, med två Worker-
bindningsfynd. Den tidigare formuleringen “audit0 findings” var ofullständig och
är rättad här. Originalrapporten är bevarad privat.

## Operatörsmisstag och aktuellt läge

Operatören skickade ctrl+c efter att Integration redan hade blivit idle/done.
Sessionen avslutades. Detta var ett misstag, inte ett planerat godkänt avbrottsfall.
Originalruns, sessions-ID, refs, commits, reviews, ocommittade filer och journaler
behölls. Ingen inaktivitets- eller ersättningssession har fabricerats.

Uppdaterad, separat pinsatt operator-audit på faktiska originalresurser visar
Coordinator LIVE, C LIVE med slot1, D STOPPED utan slot och Integration
RUNTIME_MISSING_UNCONFIRMED. Faktisk SessionRecoveryService.poll sparade
Integration ATTENTION, C CONNECTED och D WAITING_INPUT, utan ändrade original-ID:n
eller slotar och utan ny Worker/start/prompt/merge. Detta är inte bevis för
lyckad återstart eller en fullbordad avbrottsmatris. Frysta R3-gatewayfiler/argv/
fingerprints har inte hotpatchats; nya adaptrar tillskrivs inte gamla provresultat.

## Verifiering och nästa åtgärd

- 33 PASS: session recovery, separata profiler och F45-kontrollpunkter.
- 21 PASS: verklig kontrollerad stdio, metadatagräns/identitet, felklassificering,
  secretsanering och native meddelandetider. Totalt54 riktade fall, inte full suite.
- `uv run --locked ruff check .`, `uv build` och diffkontroll PASS.
- Faktisk uppdaterad read-only operator-audit verifierade Worker-profilerna men
  behöll Integration DRIFT/Attention. Ny native-pipeline med uppdaterad källa krävs.

Privata R3-kontrollpunkter: before-first-claim, baseline-workers-active,
after-integration-exit och recovery-attention-saved. Sista kontrollpunkten innehåller
konsekvent SQLite, Git-bundle/refs och arbetsfilsarkiv efter sparad recoveryjournal.

SSH-hostkey jämfördes med lokal systempublickey i separat privat known_hosts.
Befintlig BatchMode-auth till localhost nekas; ingen credentialkonfiguration
ändrades. Användaren har tillfrågats om egen SSH-anslutning från annan dator eller
befintligt autentiserat alias. Därefter återstår kontrollerat native-omprov,
hela avbrottsmatrisen och operatörens slutliga verkliga Pi-omstart efter ny aktiv
kontrollpunkt. F45-acceptans är fortfarande0/3 och E11 förblir Active.
