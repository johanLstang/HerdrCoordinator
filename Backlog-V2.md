# HerdrCoordinator · Backlogg V2

**E-21 klar på main.** Nästa kandidat är [F-84](#f-84) i [E-22](#e-22).

**Omfattning** · 9 epics, 27 tasks, 27 epic-kriterier och 81 taskkriterier. En task åt gången byggs i HerdrCoordinator. Produktens tre samtidiga Workers är ett acceptanskrav i separata prov.

**TeamPlayer** · HerdrCoordinator · `d2ee4c75-7b80-465f-83ac-1750854a8e80` · utförare och valideringsansvarig `blitterbot@gmail.com` · verifierat användar-ID `105f26a7-0648-438d-94fd-3260ac3af4ee`. Boardens epics saknar eget utförarfält. ID:n, ordning, tilldelning, beroenden, beskrivningar, acceptans och status avstämda 2026-12-15.

Gå till [leveransplanen](#prioriterad-leveransplan) eller [Kanbanöversikten](#kanbanöversikt).

## Läsordning och leveransvillkor

Följ [V2-planen](Implementationsplan-V2.md) §§1–5, [Herdr-arbetsflödet](Herdr_Workflow.md), [guiden](Epic%26Feature%20Guide.md), [AGENTS.md](AGENTS.md) och [utvecklingsprocessen](Utvecklingsprocess.md). Arkitekturhänvisningar nedan avser [V1-arkitekturen](Arkitektur%20och%20implementationsplan%20%E2%80%93%20Herdr%20-Codex%20Multi-Agent%20Workflow.md). Sökvägar är startpunkter för läsning. Nya kontrakt dokumenteras i respektive task.

1. Prioritera i tabellens ordning. V1 är levererad i [E-13](docs/reviews/E-13-final.md) och F-59 är Done. [V1-backloggen](Backlog.md) innehåller historiken. F-60 beror på F-59. Inom en epic beror varje följande task på föregående. Från E-15 beror första tasken på alla tre tasks i närmast föregående epic. Det ger 43 registrerade taskberoenden. Kontrollera dessutom föregående epics verifierade main-merge.

2. P0 motsvarar Critical och P1 High. E-20 med P1 föregår E-21 med P0 eftersom återställningen ska omfatta beslutslogg, paus och frågor. Ett hinder dokumenteras i båda statuskällorna innan ordningen kan ändras. Starta aldrig ett arkiverat kort.

3. Läs om taskens status, version, tilldelning och beroenden. Förbered eget worktree från rätt epic-branch. Sätt epicen Active vid start och plocka tasken före kodändring. Spegla TeamPlayers Pending som Planned, InProgress som Active och verkliga hinder som Attention för tasks. En påbörjad epic förblir Active till slutleverans.

4. Worker testar i tilldelat worktree och lämnar READY_FOR_REVIEW med task-ID, branch, SHA, testkommandon, utfall och begränsningar. Integration granskar aktuell bas, integrerar med --no-ff och kör eftertester före Done. Uppdatera kriterier, Kanban och underlag här med task-, epic- och merge-SHA. Redovisa verkliga prov separat från simulerade adaptrar.

5. Coordinator gör samlad build, acceptans, slutreview, PR och verifierad merge till main. Registrera PR, merge-SHA och slutprov. Synka status och epicbeskrivning med färsk version och återläsning. Epicens verifieringsantal räknas från dess tre egna kriterier.

Verifiera med versionslåset och [README](README.md), exempelvis `uv run --locked pytest`, `uv run --locked ruff check .` och `uv build --offline` när respektive kontroll är relevant. Använd separata provrepon och kort. Skydda hemligheter, användarens lokala arbete och V1-arkivet. Registrera schemaändringar och återställningsprov i samma feature som inför ändringen.

**Beslut 2026-12-16** · V2-proven använder TeamPlayer-projektet HerdrCoordinator. Reservera egna prov-epics och nya kort per lokalt projekt. Verifiera lokalt projekt-ID, tillåtna epic- och task-ID:n före skrivning. Ändra inga produktkort eller historiska prov i en provkörning.

## Prioriterad leveransplan

| Steg | Epic | Prioritet | Tasks | Resultat |
| --- | --- | --- | --- | --- |
| 1 | [E-14](#e-14) | P0 | F-60–F-62 | Verifiera V2:s tekniska förutsättningar |
| 2 | [E-15](#e-15) | P0 | F-63–F-65 | Starta och registrera valfritt projekt |
| 3 | [E-16](#e-16) | P0 | F-66–F-68 | Starta projektvärd och fyra agenter |
| 4 | [E-17](#e-17) | P0 | F-69–F-71 | Leverera en befintlig task via Coordinatorn |
| 5 | [E-18](#e-18) | P0 | F-72–F-74 | Planera arbete från samtalet |
| 6 | [E-19](#e-19) | P0 | F-75–F-77 | Fördela tre samtidiga uppdrag utan kollisioner |
| 7 | [E-20](#e-20) | P1 | F-78–F-80 | Samla frågor, beslut och översikt |
| 8 | [E-21](#e-21) | P0 | F-81–F-83 | Återställ efter avbrott och uppgradera säkert |
| 9 | [E-22](#e-22) | P0 | F-84–F-86 | Kör användarprov och leverera V2 |

**Beslutspunkter** · Efter E-14 väljs isoleringsmetoden. Efter E-18 utvärderas första användarpiloten. Efter E-20 utvärderas tre samtidiga uppdrag innan omstart och uppgradering provas. Slutproven A–H beskrivs i [V2-planens provmatris](Implementationsplan-V2.md#5-prov-på-pin).

**Gemensamt kontrakt** · Projektvärden kontrollerar identitet, behörighet och resultat av varje operation. Coordinatorn fattar beslut, intern integration kontrollerar leveransen och Worker har endast sitt uppdrag. TeamPlayer styr status och administrativ ägare. Git, Herdr och beständig lokal journal styr tekniska bevis. Stäm av okända utfall före nytt försök. Håll V2:s målbranch i provprojektet åtskild från HerdrCoordinators egen main.

<a id="e-14"></a>
## Epic E-14 · Verifiera V2:s tekniska förutsättningar

**Fas 14 · P0 · Done · 3/3** · TeamPlayer Epic-ID `58e2c764-bc5c-42a2-97da-6ccb3da94a49`

[Slutverifiering](docs/reviews/E-14-final.md) · [PR #14](https://github.com/johanLstang/HerdrCoordinator/pull/14) · `521b79d56a4482335779e897f90fb00f0b448d74`.

**Resultat.** Prova att tre lediga Workers kan ta emot och lämna tillbaka uppdrag i samma Herdr-arbetsyta. Dokumentera den metod som projektvärden ska använda.

**Förutsättningar och gräns.** E-13 ska vara verifierad på main. Pilotens arbetsyta, privat Codex-profil, disponibla worktrees och separata testkort. Ingen ändring av ordinarie projekt.

**Risk och åtgärd.** Ett processbyte kan förlora en öppen fråga. Stoppa införandet om session och gammal skrivbehörighet inte kan hanteras säkert.

**Källa och leverans.** [V2-plan](Implementationsplan-V2.md) §3 E-14. Branch `feature/epic-e14`. Gemensamma leveransvillkor gäller.

- [F-60](#f-60) Prova fyra Codex-agenter och säkert uppdragsbyte på Pi
- [F-61](#f-61) Filtrera arkiverade TeamPlayer-kort och pröva beroenden
- [F-62](#f-62) Fastställ behörigheter för Coordinator, intern integration och Workers

### Epicacceptans

- [x] **E-14.A1** Fyra verkliga Codex-agenter identifieras och en Worker rapporterar tillbaka utan ny användarprompt.
- [x] **E-14.A2** Arkiverade kort saknas i det körbara urvalet. Ett avbrutet prov ger inget leveransbevis.
- [x] **E-14.A3** Efter uppdragsbyte nekas gamla anrop. Vald metod, resursmätningar och eventuellt beslut om processbyte är dokumenterade.

<a id="f-60"></a>
### Task F-60 · Prova fyra Codex-agenter och säkert uppdragsbyte på Pi

**E-14 · Fas 14 · P0 · Done** · TeamPlayer Task-ID `5c1ea45a-027b-4c7a-9759-1192e1ff2095`

**Beroenden** · F-59. E-13 ska vara verifierad och mergad till main. Coordinator förbereder epic-branchen från aktuell main. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-14 och F-60, §§2, 4–5. V1-arkitekturen §§7, 17, 19–20. Branch `task/e14-f60`.

**Mål** · Prova en Coordinator och tre lediga Codex-Workers i en disponibel Herdr-arbetsyta på Pi:n. Testa panelidentifiering, privat runtime, rapport tillbaka utan ny användarprompt och byte mellan två task-worktrees.

**Berör** · [`herdr.py`](src/orchestrator/adapters/herdr.py), [`pin_codex.py`](src/orchestrator/pin_codex.py), [`runtime_lifecycle_service.py`](src/orchestrator/application/runtime_lifecycle_service.py)

**Arbetsinstruktion för Codex**

Skapa ett reproducerbart prov med separat Herdr-session, privat Codex och två temporära task-worktrees. Mät starttid och minne. Prova neutral läsmiljö med uppdragsbundna verktyg och ett byte A → B. Stoppa endast egna provresurser.

Spara panel-, process-, sessions- och uppdrags-ID före och efter byte. Redovisa om samma session fungerar eller om säkert processbyte kräver beslut. Ändra inte V1:s driftprofil.

**Verifiering** · Verkligt Pi-prov med tidslinje, två återanvändningsförsök och en kvarstående fråga.

**Acceptanskriterier**

- [x] **F-60.A1** En Coordinator och tre lediga Workers kan identifieras samtidigt i den valda arbetsytan.
- [x] **F-60.A2** En Worker tar emot A och rapporterar resultat till Coordinatorn utan ny operatörsprompt.
- [x] **F-60.A3** Vid byte till B nekas skrivning i A och anrop från den gamla bindningen. Öppen fråga förblir knuten till rätt session.

**Verifierat 2026-12-16** · [Pi-prov och metod](docs/runtime/F-60.md) · [tidslinje](docs/runtime/F-60.jsonl). `uv run --locked python tests/native_f60_probe.py "$runtime"` och `uv run --locked pytest -q tests/test_pin_codex.py tests/test_codex_execution.py tests/test_f60_probe.py` med privat binär. 15 passerade före och efter merge.

Integration godkänner READY_FOR_REVIEW. 15 tester och Ruff godkända. Kontrollerat diff, sessionsidentiteter, båda nekade byten, ack, fråge-ID, avgränsad städning och sanerad tidslinje. Provet omfattar verktygsbunden filskrivning i läsprofil. Ingen ändring av V1. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `ab18efb310b8544e240994bcb9a4a5378d453f91` mot `e24962ed2ca187d789d5df721b3da9c96636f430`. Merge `e945b18676f6c6e1ad83ec5e0d69891132d5c065`.

<a id="f-61"></a>
### Task F-61 · Filtrera arkiverade TeamPlayer-kort och pröva beroenden

**E-14 · Fas 14 · P0 · Done** · TeamPlayer Task-ID `87df6b74-f4f8-4ae2-947f-2cd599140b99`

**Beroenden** · F-60. E-13 ska vara verifierad och mergad till main. F-60 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-14 och F-61, §§2, 4–5. V1-arkitekturen §§6, 16, 18. Branch `task/e14-f61`.

**Mål** · Uppdatera TeamPlayer-kontraktet för arkivering. Läs `isArchived` för både epics och tasks. Filtrera före urval och skilj arkiverade beroenden från saknade. Säkerställ att `Cancelled` aldrig uppfyller ett leveransberoende.

**Berör** · [`teamplayer.py`](src/orchestrator/domain/teamplayer.py), [`teamplayer_reader.py`](src/orchestrator/application/teamplayer_reader.py), [`task_selection_service.py`](src/orchestrator/application/task_selection_service.py)

**Arbetsinstruktion för Codex**

Läs isArchived för epics och tasks. Håll arkivhistorik skild från aktiv översikt och schemaläggning. Hantera äldre svar utan fält enligt verifierad kontraktsversion. Avvisa otydliga värden.

Förklara om ett beroende är saknat, arkiverat eller avbrutet. Kräv verifierat leveransbevis innan ett arkiverat beroende tillgodoräknas. Ändra inga provkort.

**Verifiering** · Fryst anonymiserad V1-bild med 155 tasks och 96 arkiverade, kompletterad med arkiverad Pending, Cancelled, dold epic och saknat beroende. Kontrollera även läsning via MCP.

**Acceptanskriterier**

- [x] **F-61.A1** V1-bilden ger 59 synliga produktkort och inga körbara tasks utan hårdkodade antal.
- [x] **F-61.A2** Varken arkiverad task eller task under arkiverad epic kan väljas, även efter ny läsning.
- [x] **F-61.A3** Cancelled ger aldrig ett uppfyllt beroende. Avvikande eller okänd historik ger ett spårbart vänteskäl.

**Verifierat 2026-12-16** · [Arkivkontrakt](docs/teamplayer/F-24-lasning.md#f-61--arkiv-och-beroenden). `uv run --locked pytest -q tests/test_teamplayer_reader.py tests/test_task_selection.py tests/test_coordinator_claim.py tests/test_teamplayer_sync.py -k f61` gav 20 godkända fall före och efter merge. 177 tester för synk/läsning/urval och 57 för schemaläggning/claim under utveckling. Ruff godkänd. Verklig MCP-läsning på mergecommiten gav 22/86 synliga och 39/96 arkiverade epics/tasks.

Integration godkänner READY_FOR_REVIEW. Kontrollerat det anonyma underlaget, dubbel läsning, arkivgräns, återval, aktuell leverans med Git-/SQLite-bevis och spärr före synk. V1:s katalog och läsprov med ny MCP verifierade. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `d192522c212f7a37d43321dde83f7d8846e69db4` mot `64668229cf13a18bce5f50fb02a14e43f5476d8d`. Merge `f5e6761f6cd09adfa20485942494ed5aebf88fa6`.

<a id="f-62"></a>
### Task F-62 · Fastställ behörigheter för Coordinator, intern integration och Workers

**E-14 · Fas 14 · P0 · Done** · TeamPlayer Task-ID `fbe84446-06f9-4823-aa89-f6ba52f51b46`

**Beroenden** · F-61. E-13 ska vara verifierad och mergad till main. F-61 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-14 och F-62, §§2, 4–5. V1-arkitekturen §§4–5, 21, 31. Branch `task/e14-f62`.

**Mål** · Fastställ kontrakt för intern integration, sessioner, meddelanden och återkallad skrivbehörighet. Prova att en Worker nekas egen review, merge, boardändring och åtkomst till tidigare uppdrag.

**Berör** · [`policy.py`](src/orchestrator/domain/policy.py), [`principal.py`](src/orchestrator/mcp/principal.py), [`integration_control_service.py`](src/orchestrator/application/integration_control_service.py)

**Arbetsinstruktion för Codex**

Dokumentera beslutet från F-60 och inför testbara behörighetskontrakt. Bind avsändare till projekt, session, task-run och tilldelningsrevision. Låt betrodd intern integration validera begärda operationer.

Versionera meddelandeformat för uppdrag, rapport och kvittens. Återkalla föregående rättigheter före byte. Vid osäker isolering dokumenteras hindret innan E-15.

**Verifiering** · Rollmatris med äkta och främmande anslutningar, återspelade meddelanden och omstart. Bifoga beslut och negativa prov.

**Acceptanskriterier**

- [x] **F-62.A1** En aktuell bindning tillåter endast egna uppdragsoperationer. En ledig Worker har ingen taskåtkomst.
- [x] **F-62.A2** Worker nekas egen review, merge, direkt boardändring och åtkomst till annat projekt även med förfalskad roll i nyttolasten.
- [x] **F-62.A3** Efter återkallelse nekas gamla anrop. Vald metod och begränsningar är förenliga med F-60.

**Verifierat 2026-12-16** · [Beslut och rollmatris](docs/runtime/F-62.md). `uv run --locked pytest -q tests/test_assignment_authority.py tests/test_mcp.py` gav 29 godkända fall före och efter merge. Ruff godkänd.

Integration godkänner READY_FOR_REVIEW. Granskade rollgränser, lås vid återkallelse, isolering mellan projekt och byte av värdinstans. Leveransen är kontrakt och behörighetskontroll. Journal och faktisk inkoppling i värden följer i E-16–E-17. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `2dd405b3388684365abf22309780482d640d3911` mot `43718ee41676d8a15824ee5f738a182011e75354`. Merge `0e5d7e719fa247a0c9ba835456dedcfe441754c1`.

<a id="e-15"></a>
## Epic E-15 · Starta och registrera valfritt projekt

**Fas 15 · P0 · Done · 3/3** · TeamPlayer Epic-ID `d711ff1f-be6e-4181-b5ff-6e4fb1ff396c`

[Slutverifiering](docs/reviews/E-15-final.md) · [PR #15](https://github.com/johanLstang/HerdrCoordinator/pull/15) · `3b4b1a93222218172c481d2edbfed9d8adff2692`.

**Resultat.** Starta från den aktuella panelen och koppla en katalog till rätt Git-repo, målbranch och TeamPlayer-projekt utan pilotskript.

**Förutsättningar och gräns.** E-14 ska vara verifierad på main. Ny eller befintlig arbetsyta, Git och konto med Write till vald board. Ingen agenttilldelning ännu.

**Risk och åtgärd.** Två kloner kan ha samma fjärr-URL. Kontrollera lokal identitet och begär ett uttryckligt val vid tvetydighet.

**Källa och leverans.** [V2-plan](Implementationsplan-V2.md) §3 E-15. Branch `feature/epic-e15`. Gemensamma leveransvillkor gäller.

- [F-63](#f-63) Hitta rätt Herdr-panel, Git-rot och registrering
- [F-64](#f-64) Guida Git-anslutning utan att skriva över filer
- [F-65](#f-65) Registrera TeamPlayer och skydda AgentCoordinator-katalogen

### Epicacceptans

- [x] **E-15.A1** Ny katalog, befintligt repo och registrerat worktree hittar rätt projekt utan ingrepp i andra paneler.
- [x] **E-15.A2** Två separata projekt delar installation utan att dela registrering. Avbruten guide återupptas utan dataförlust.
- [x] **E-15.A3** Fel konto, länk eller spårad katalog stoppar skrivning. Projektminne och credentials hamnar inte i Git.

<a id="f-63"></a>
### Task F-63 · Hitta rätt Herdr-panel, Git-rot och registrering

**E-15 · Fas 15 · P0 · Done** · TeamPlayer Task-ID `cee0fec7-f22d-42bf-8b8a-4c9128439b24`

**Beroenden** · F-60, F-61, F-62. E-14 ska vara verifierad och mergad till main. Coordinator förbereder epic-branchen från aktuell main. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-15 och F-63, §§2, 4–5. V1-arkitekturen §§7–10, 28. Branch `task/e15-f63`.

**Mål** · Implementera start från aktuell Herdr-panel, identifiera befintligt repo och hitta primär projektrot från worktree. Utanför Herdr visas en startinstruktion. Återanvänd servern och lämna andra paneler orörda.

**Berör** · [`cli.py`](src/orchestrator/cli.py), [`herdr.py`](src/orchestrator/adapters/herdr.py), [`git.py`](src/orchestrator/adapters/git.py)

**Arbetsinstruktion för Codex**

Inför ingången herdr-coordinator start med läsande upptäckt. Härled aktuell server, arbetsyta och panel. Identifiera Git-toppen och gemensam Git-katalog även i ett länkat worktree.

Returnera hittat projekt, behov av guide eller konkret avstämningsfel. Skapa ingen nästlad Herdr-session och välj aldrig projekt enbart efter remote-URL.

**Verifiering** · Temporärt repo med underkatalog och länkat worktree, två kloner av samma remote samt verklig ny och befintlig Herdr-panel. Prov A och B.

**Acceptanskriterier**

- [x] **F-63.A1** Start från rot, underkatalog och registrerat worktree identifierar samma projekt.
- [x] **F-63.A2** Separata kloner förväxlas inte. Saknat repo leder till guide och tvetydig registrering stoppar automatisk anslutning.
- [x] **F-63.A3** Start utanför Herdr visar en användbar instruktion. Inga främmande paneler eller filer påverkas.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_project_start.py tests/test_task_start_cli.py tests/test_task_changes_cli.py tests/test_task_review_cli.py tests/test_herdr_restart.py`. 37 godkända prov före och efter merge. [Verklig ny och befintlig panel, worktree och CLI](docs/runtime/F-63.md). Ruff passerade.

Integration godkänner READY_FOR_REVIEW. Verifierat att start läser anropande panel, att Git- och registreringsidentitet stämmer samt att fel stoppar upptäckt utan att skapa resurser. V1:s explicita flaggor är kvar. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `6646777e594f9c9902427e4a8ac054be4de03651` mot `636764c8c9007cb60c259d88ee9c18951a00b989`. Merge `787b1e041c45d57d047f4e7d9f8f1b0e2b77a904`.

<a id="f-64"></a>
### Task F-64 · Guida Git-anslutning utan att skriva över filer

**E-15 · Fas 15 · P0 · Done** · TeamPlayer Task-ID `e6609682-7d20-4376-a898-2e7aff926fe4`

**Beroenden** · F-63. E-14 ska vara verifierad och mergad till main. F-63 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-15 och F-64, §§2, 4–5. V1-arkitekturen §§8–10, 30. Branch `task/e15-f64`.

**Mål** · Bygg första-start-guiden. Erbjud kloning till tom katalog, nytt lokalt repo eller anslutning till befintligt repo. Hantera katalog med filer, repo utan första commit och saknad målbranch utan överskrivning.

**Berör** · [`cli.py`](src/orchestrator/cli.py), [`git.py`](src/orchestrator/adapters/git.py), [`worktree_service.py`](src/orchestrator/application/worktree_service.py)

**Arbetsinstruktion för Codex**

Erbjud anslutning till befintligt repo, kloning till tom katalog och lokal initiering. Visa mål och befintliga filer före ändring. Hantera repo utan första commit och oklart branchval med konkreta nästa steg.

Spara och återläs val och genomfört steg. Kontrollera faktiskt Git-läge efter avbrott. Undvik att logga inloggningsuppgifter i remote-adresser.

**Verifiering** · Prov A med lokal bare-remote, tom och fylld katalog, avbruten kloning och nytt repo utan HEAD. Jämför filhashar och refs.

**Acceptanskriterier**

- [x] **F-64.A1** Befintligt repo återanvänds. Kloning och initiering sker endast enligt användarens val.
- [x] **F-64.A2** En fylld katalog, avbrutet val och tvetydig branch lämnar befintligt innehåll intakt.
- [x] **F-64.A3** Återstart efter utförd Git-operation ger ingen ny klon eller dubbel initiering. Saknad bas blockerar taskstart.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_project_start.py tests/test_task_start_cli.py tests/test_task_changes_cli.py tests/test_task_review_cli.py tests/test_herdr_restart.py tests/test_git_guide.py`. 47 godkända prov före och efter merge. [Git-guide och avbrott](docs/runtime/F-64.md). Verkliga lokala Git-operationer med isolerade testdata, inga externa kloner. Ruff passerade.

Integration godkänner READY_FOR_REVIEW. Kontrollerat Git-kommandon, vald katalog, skydd mot kloning i fylld katalog, privata kvitton och återläsning efter avbrott. Inga tvingade ändringar av refs eller användarfiler. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `ac112af3e7724cad913b0381602ca3c193217f6e` mot `3f3b84a8107cf73ce04c78dc3eb42a01a2ec35ff`. Merge `dfff2c85fcaaf595b600235a0343021e04912973`.

<a id="f-65"></a>
### Task F-65 · Registrera TeamPlayer och skydda AgentCoordinator-katalogen

**E-15 · Fas 15 · P0 · Done** · TeamPlayer Task-ID `dcdb8186-3a55-465f-b14c-54cfd960eec9`

**Beroenden** · F-64. E-14 ska vara verifierad och mergad till main. F-64 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-15 och F-65, §§2, 4–5. V1-arkitekturen §§6, 11, 29–30. Branch `task/e15-f65`.

**Mål** · Välj och verifiera konto, TeamPlayer-projekt, Write, målbranch och testkommandon. Skapa `AgentCoordinator/` med versionsmärkt registrering, projektlås och återupptagbara delsteg.

**Berör** · [`config.py`](src/orchestrator/config.py), [`store.py`](src/orchestrator/persistence/store.py), [`teamplayer_mcp.py`](src/orchestrator/adapters/teamplayer_mcp.py)

**Arbetsinstruktion för Codex**

Visa valbara TeamPlayer-projekt. Kontrollera get_me, projekt-ID och Write. Spara lokal identitet, målbranch och granskade verifieringskommandon enligt V2-planens projektkatalog. Fråga bara om saknade uppgifter.

Lås projektet och skriv registreringen atomiskt. Kontrollera befintligt innehåll, länkar och spårning före lokal Git-exkludering. Skydda data även mot Worker och tester under samma konto.

**Verifiering** · Prov A och G med två projekt, avbruten registrering, fel konto, läsbehörighet, länk och redan spårad katalog. Kontrollera git status och faktisk sandbox.

**Acceptanskriterier**

- [x] **F-65.A1** Två projekt kan registreras oberoende med samma installation. Återstart bevarar verifierade val.
- [x] **F-65.A2** Otillräcklig åtkomst, ändrad repoidentitet eller osäker katalog stoppar skrivning utan att ersätta data.
- [x] **F-65.A3** Registrering, kördata och hemligheter hamnar inte i Git. Worker och testprocess nekas åtkomst till privat projektminne.

**Verifierat 2026-12-16** · `F65_READ_PROFILE=/tmp/hc-f60-eDGpQ4JM/runtime/read.json uv run --locked pytest -q tests/test_project_start.py tests/test_task_start_cli.py tests/test_task_changes_cli.py tests/test_task_review_cli.py tests/test_herdr_restart.py tests/test_git_guide.py tests/test_registration.py`. 60 godkända prov före och efter merge. [Registrering och isolering](docs/runtime/F-65.md). Två kloner på samma board, verklig MCP, Herdr och Linux-sandbox. Ruff passerade.

Integration godkänner READY_FOR_REVIEW. Verifierat omval av konto och Write, säker publicering utan överskrivning, Git-undantag samt isolerad verifiering. Samma board tillåts med olika lokala projektidentiteter. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `a73fe87c3c1189ec06ebccafee4bc1eda580954d` mot `3130704d0e0bca176e3b2319284ea8e8864df0d0`. Merge `d84cf2d2a08f0130a60aaf243bd3afdaa779b196`.

<a id="e-16"></a>
## Epic E-16 · Starta projektvärd och fyra agenter

**Fas 16 · P0 · Done · 3/3** · TeamPlayer Epic-ID `c44a838f-fd2c-4f60-a17b-01ca6b70a859`

[Slutverifiering](docs/reviews/E-16-final.md) · [PR #16](https://github.com/johanLstang/HerdrCoordinator/pull/16) · `7c89d984707a6fa25e79ca058fd0d84d4e6f305e`.

**Resultat.** Starta en projektvärd med en Coordinator och tre lediga Workers. Gör samtidiga starter säkra.

**Förutsättningar och gräns.** E-15 ska vara verifierad på main. Registrering och godkänd isoleringsmetod. Prov i en egen Herdr-arbetsyta. Ingen produktionskö startas.

**Risk och åtgärd.** Panelnamn kan återanvändas. Avstäm process, session och projekt innan en tidigare start accepteras.

**Källa och leverans.** [V2-plan](Implementationsplan-V2.md) §3 E-16. Branch `feature/epic-e16`. Gemensamma leveransvillkor gäller.

- [F-66](#f-66) Installera en ensam projektvärd med beständig händelsekö
- [F-67](#f-67) Starta och återanslut Coordinator och tre väntande Workers
- [F-68](#f-68) Skilj tre V2-platser från körningar och bevara V1-gränsen

### Epicacceptans

- [x] **E-16.A1** Två startanrop i samma projekt ger en värd, en Coordinator och tre unika Workers.
- [x] **E-16.A2** Vid avbrott i tredje Worker-starten bevaras de andra. Enbart verifierat saknad del får startas om.
- [x] **E-16.A3** Lediga Workers saknar skrivrätt och uppdrag. V1:s kapacitetsgräns består vid läsning av V1-profiler.

<a id="f-66"></a>
### Task F-66 · Installera en ensam projektvärd med beständig händelsekö

**E-16 · Fas 16 · P0 · Done** · TeamPlayer Task-ID `fd257b13-a217-4d03-a3c1-0d59f407987e`

**Beroenden** · F-63, F-64, F-65. E-15 ska vara verifierad och mergad till main. Coordinator förbereder epic-branchen från aktuell main. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-16 och F-66, §§2, 4–5. V1-arkitekturen §§3–5, 11, 29–30. Branch `task/e16-f66`.

**Mål** · Flytta den projektbundna sammansättningen av tjänster från provmiljön till en installerbar projektvärd. Inför en ensam aktiv ägare per projekt, beständig händelsekö och kontrollerat stopp.

**Berör** · [`cli.py`](src/orchestrator/cli.py), [`process_lock.py`](src/orchestrator/process_lock.py), [`store.py`](src/orchestrator/persistence/store.py), [`coordinator_runtime_service.py`](src/orchestrator/application/coordinator_runtime_service.py)

**Arbetsinstruktion för Codex**

Flytta den körbara sammansättningen av adaptrar och tjänster till produktpaketet. Låt projektvärden äga en registrering, ta emot händelser och driva kön även när användaren är tyst.

Spara operation, unik händelsenyckel och kvittensläge. Stoppa nya tilldelningar vid avstängning. Återläs oklara effekter före omstart. Inga importer från provvärdarna i tests.

V2-databasen har eget application_id 0x48435632 och user_version 1. Verifiera registreringsfingeravtryck, unik händelse och operation, samt pending → running → recorded → acked. Vid SIGKILL efter sparat resultat ska kvittensen förbli identisk även om målcommit flyttats. Se docs/runtime/F-66.md.

**Verifiering** · Starta två konkurrerande processer i samma projekt och en i ett annat. Avbryt mellan mottagning och kvittens. Kontrollera ren installation.

**Acceptanskriterier**

- [x] **F-66.A1** Endast en aktiv projektvärd kan äga samma projekt. Ett separat projekt blockeras inte.
- [x] **F-66.A2** En händelse behandlas utan ny användarprompt. En dubblett ger samma resultat över omstart.
- [x] **F-66.A3** Kontrollerat stopp bevarar oavslutat arbete. Det installerade paketet fungerar utan utvecklingscheckout.

**Verifierat 2026-12-16** · `F65_READ_PROFILE=/tmp/hc-f60-eDGpQ4JM/runtime/read.json uv run --locked pytest -q tests/test_project_host.py tests/test_registration.py tests/test_project_start.py tests/test_persistence.py tests/test_process_ownership.py`. 41 godkända prov före och efter merge. [Projektvärd, kö och återtagning](docs/runtime/F-66.md). Ruff och wheel passerade. Tre Pi-starter gav två oberoende värdar, omstart gav identisk kvittens.

Integration godkänner READY_FOR_REVIEW. Verifierat processlås per Git-identitet, registreringsbunden SQLite utan V1-migrering, omstart med sparat resultat och avvisad okänd operation. Enbart observationer har tillåtits. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `ff93879c4418534750f0b217886ec2cce2c83885` mot `20646e5f6fef158c7a6f3d4081a58f1a281a3b26`. Merge `d79d7a91a47a3508a02df30d7ee5722d07d0848d`.

<a id="f-67"></a>
### Task F-67 · Starta och återanslut Coordinator och tre väntande Workers

**E-16 · Fas 16 · P0 · Done** · TeamPlayer Task-ID `bcb95aef-f64b-47a9-9324-fc29dbd27ea7`

**Beroenden** · F-66. E-15 ska vara verifierad och mergad till main. F-66 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-16 och F-67, §§2, 4–5. V1-arkitekturen §§7, 17, 19, 28. Branch `task/e16-f67`.

**Mål** · Starta Coordinatorn i den valda arbetsytan och tre namngivna lediga Workers. Spara server, arbetsyta, panel, process, Codex-session och profil för varje agent. Visa startfel per Worker.

**Berör** · [`herdr.py`](src/orchestrator/adapters/herdr.py), [`coordinator_session_service.py`](src/orchestrator/application/coordinator_session_service.py), [`runtime_start_service.py`](src/orchestrator/application/runtime_start_service.py)

**Arbetsinstruktion för Codex**

Använd F-60:s verifierade metod. Starta en Coordinator och tre särskiljbara Workers i vald arbetsyta. Spara server, arbetsyta, panel, PID med starttid, Codex-session och profil före användning.

Vid dubbel start ska användaren hänvisas till befintlig Coordinator. Redovisa delvis startat team. Återförsök endast efter säker observation av att avsedd process saknas.

Bindning v1 i AgentCoordinator/runtime per roll. Kontrollera server, arbetsyta, terminal, processens starttid och installerad läsprofil. Ofullständig start utan Codex-ID får endast ersättas efter verifierad processfrånvaro. Se docs/runtime/F-67.md.

**Verifiering** · Prov B på Pi med två startpaneler, avbrott vid Worker 3 och en främmande panel med liknande namn. Kontrollera processlistan före och efter.

**Acceptanskriterier**

- [x] **F-67.A1** Normal start visar fyra unika agenter och tre lediga Workers utan taskbehörighet.
- [x] **F-67.A2** Dubbel start återanvänder rätt Coordinator och ger inga extra processer eller kort.
- [x] **F-67.A3** Fel vid tredje Worker-starten visas separat och återförsök bevarar de två levande sessionerna.

**Verifierat 2026-12-16** · `F65_READ_PROFILE=/tmp/hc-f60-eDGpQ4JM/runtime/read.json uv run --locked pytest -q tests/test_project_host.py tests/test_registration.py tests/test_project_start.py tests/test_persistence.py tests/test_process_ownership.py tests/test_project_team.py tests/test_assignment_authority.py tests/test_herdr_restart.py`. 86 godkända prov före och efter merge. [Verklig Pi-start, avbrott och återanslutning](docs/runtime/F-67.md). Ruff passerade. Tre identiteter bevarades vid avbrott i Worker-3. Kontroll av V1-kapacitet kvarstår i F-68.

Integration godkänner READY_FOR_REVIEW. Identiteter kontrollerade mot Linux, Herdr och Codex. Levande okänd transport och ändrad PID ger ingen ersättare. Samma samtalspanel och fyra sessioner återlästes. Inga uppdragsverktyg aktiverade. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `ae687db4dd88817885f5cd362e1b07213b147053` mot `e7c27144a49e744c2a5e22dfaac758b8c21c86cf`. Merge `471d6b5bda320e249be2d40f6604a2c5b69cebc8`.

<a id="f-68"></a>
### Task F-68 · Skilj tre V2-platser från körningar och bevara V1-gränsen

**E-16 · Fas 16 · P0 · Done** · TeamPlayer Task-ID `9b9ba336-c741-4072-b183-b3c5c9686521`

**Beroenden** · F-67. E-15 ska vara verifierad och mergad till main. F-67 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-16 och F-68, §§2, 4–5. V1-arkitekturen §§11–13, 17, 29. Branch `task/e16-f68`.

**Mål** · Skilj Worker-plats från task-run. Inför tre platser i V2-konfiguration, domänmodell, lagring, kapacitetskontroller och återanslutning. Behåll V1:s gränser vid läsning av V1-konfiguration.

**Berör** · [`config.py`](src/orchestrator/config.py), [`models.py`](src/orchestrator/domain/models.py), [`worker_slots.py`](src/orchestrator/application/worker_slots.py), [`store.py`](src/orchestrator/persistence/store.py)

**Arbetsinstruktion för Codex**

Modellera beständiga Worker-identiteter och tillfälliga uppdragsbindningar separat. Uppdatera validering, reservation, frisläppning, översikt och recovery för kapaciteten tre i V2.

Versionsstyr konfiguration och lagring. Behåll högst två för V1. Kontrollera unik taskägare och Worker inom transaktion. Pilotläget med ett aktivt uppdrag gäller till E-19.

V2Capacity version 2 låser pilotens tre Worker-platser till en aktiv tilldelning. Projektkön uppgraderas till user_version 2 med workers och assignments. Verifiera stabilt Worker-ID över ändrad session, bevarad kö och avvisad release när inaktivitet är oklar. Se docs/runtime/F-68.md.

**Verifiering** · Testa V1- och V2-profiler, samtidiga anspråk, dubbel release, återöppnad SQLite och otillåten fjärde plats.

**Acceptanskriterier**

- [x] **F-68.A1** V2 kan registrera tre lediga platser utan att skapa task-runs. V1 accepterar fortfarande högst två.
- [x] **F-68.A2** En task har högst en aktiv ägare och en Worker högst en aktiv task även vid parallella anrop.
- [x] **F-68.A3** Omstart återskapar rätt bindningar. Ogiltig plats, gammal revision eller osäker inaktivitet ger ingen frisläppning.

**Verifierat 2026-12-16** · `F65_READ_PROFILE=/tmp/hc-f60-eDGpQ4JM/runtime/read.json uv run --locked pytest -q tests/test_project_host.py tests/test_registration.py tests/test_project_start.py tests/test_persistence.py tests/test_process_ownership.py tests/test_project_team.py tests/test_assignment_authority.py tests/test_herdr_restart.py tests/test_project_slots.py tests/test_worker_slots.py tests/test_startup.py`. 133 godkända prov före och efter merge. [Tre Worker-platser och schema 2](docs/runtime/F-68.md). Ruff passerade. Verklig uppgradering, dubbel start och omstart, oförändrade Worker-ID:n och noll uppdrag. Samtidiga anspråk i SQLite med kontrollerade adaptersvar.

Integration godkänner READY_FOR_REVIEW. Granskad transaktionell uppgradering av V2, tre stabila identiteter och en aktiv pilottilldelning. Kontrollerat unika aktiva ägare, nekad fjärde plats, stale release och återöppning. V1:s tvåplatsgräns oförändrad. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `23027006848054d9b232d185a52402f008763f3e` mot `7347ce40f5db6441d861d3e86c8335f87784aa5c`. Merge `60d4ccc7fb98f3f8c23a092bedb71abed1792075`.

<a id="e-17"></a>
## Epic E-17 · Leverera en befintlig task via Coordinatorn

**Fas 17 · P0 · Done · 3/3** · TeamPlayer Epic-ID `0c911319-e1bd-4c25-b6d6-4e26c7938875`

[Slutverifiering](docs/reviews/E-17-final.md) · [PR #17](https://github.com/johanLstang/HerdrCoordinator/pull/17) · `64db7e063012599c4682e94f29098aa0d588ebd4`.

**Resultat.** Leverera ett befintligt testkort från Coordinatorns samtal till verifierad målbranch med två Workers i vänteläge.

**Förutsättningar och gräns.** E-16 ska vara verifierad på main. Tilldelat provkort, isolerat repo, testkommando och PR-möjlighet. Reservera hela projektets skrivområde till E-19.

**Risk och åtgärd.** Gammal review eller okänt mergeutfall kan ge fel leverans. Bind beslutet till commitparet och läs tillbaka resultatet.

**Källa och leverans.** [V2-plan](Implementationsplan-V2.md) §3 E-17. Branch `feature/epic-e17`. Gemensamma leveransvillkor gäller.

- [F-69](#f-69) Tilldela ett befintligt testkort och verifiera startkvittensen
- [F-70](#f-70) Kvittera Worker-rapporter och genomför korrigering i rätt session
- [F-71](#f-71) Leverera via intern integration till verifierad målbranch

### Epicacceptans

- [x] **E-17.A1** En Worker levererar ett granskat kort genom intern integration. De andra två förblir lediga.
- [x] **E-17.A2** Dubblerad rapport och nätavbrott skapar varken ny commitkedja, merge eller statusskrivning.
- [x] **E-17.A3** Ändrad bas kräver ny review. Både main och en annan registrerad målbranch klarar slutprov.

<a id="f-69"></a>
### Task F-69 · Tilldela ett befintligt testkort och verifiera startkvittensen

**E-17 · Fas 17 · P0 · Done** · TeamPlayer Task-ID `0e6c0698-ad38-4bd7-ad67-de457a37b7ed`

**Beroenden** · F-66, F-67, F-68. E-16 ska vara verifierad och mergad till main. Coordinator förbereder epic-branchen från aktuell main. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-17 och F-69, §§2, 4–5. V1-arkitekturen §§9–10, 15, 18–19. Branch `task/e17-f69`.

**Mål** · Låt Coordinatorn välja ett befintligt tilldelat testkort, kontrollera beroenden och reservera en Worker. Skapa task-branch och worktree från verifierad epicbas. Kräv korrelerad startkvittens före commit.

**Berör** · [`task_selection_service.py`](src/orchestrator/application/task_selection_service.py), [`task_start_service.py`](src/orchestrator/application/task_start_service.py), [`worker_commit_service.py`](src/orchestrator/application/worker_commit_service.py)

**Arbetsinstruktion för Codex**

Välj ett körbart testkort från Coordinatorns samtal. Läs om version, ägare, beroenden och epicbas. Reservera en Worker och hela projektets skrivområde innan branch och isolerat worktree skapas.

Spara run, startavsikt och korrelations-ID. Tillåt commit först efter verifierad WORKING-kvittens i rätt session. Behåll ursprunglig nyckel vid för tidig begäran.

Projektkön version 3 kopplar work.task och work.run till en aktiv reservation. Varje pilotorder binder lokalt projekt, tillåtna kort, version, SHA och filer. Kontrollera återspelning av samma körning och tidigt commitförsök med bibehållen nyckel. Se docs/runtime/F-69.md.

**Verifiering** · Verkligt tilldelat provkort, två försök till start och tidigt commitanrop. Prova fel ägare, arkiverat kort och ändrad bas.

**Acceptanskriterier**

- [x] **F-69.A1** Ett giltigt kort får ett task-worktree, en ägare och en start. Två Workers väntar utan skrivrätt.
- [x] **F-69.A2** En inaktuell version, fel tilldelning eller saknat beroende hindrar start innan någon ny resurs tas i bruk.
- [x] **F-69.A3** Commit före kvittens nekas. Återförsök efter rätt kvittens ger exakt en commit för samma begäran.

**Verifierat 2026-12-16** · `F65_READ_PROFILE=/tmp/hc-f60-eDGpQ4JM/runtime/read.json uv run --locked pytest -q tests/test_project_delivery.py tests/test_project_host.py tests/test_project_team.py tests/test_project_slots.py tests/test_registration.py tests/test_assignment_authority.py tests/test_worker_commit.py`. 84 godkända prov före och efter merge. [Pilotorder och kvittens](docs/runtime/F-69.md). Verkligt TeamPlayer-kort och fyra Codex-sessioner, en commit och fem godkända prov i testrepon. Ruff passerade.

Integration godkänner READY_FOR_REVIEW. Konto, tillåtna provkort, bas och revision kontrollerade före anspråk. GitAdapter skapar en avgränsad commit med verifierad kvittens. Två beställningar läste samma run och SHA. Kvarstående pilottilldelning inväntar rapport och integration. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `10d0a5c30a4a764d983360a8cb5aad7780961280` mot `94a08a7908188da39605b41eb5a094d4d4269d8a`. Merge `c888d56efb16e5fe9728f85dfcbf207c98d16c89`.

<a id="f-70"></a>
### Task F-70 · Kvittera Worker-rapporter och genomför korrigering i rätt session

**E-17 · Fas 17 · P0 · Done** · TeamPlayer Task-ID `f4cb7c99-55a1-444b-b57b-425674fc53a9`

**Beroenden** · F-69. E-16 ska vara verifierad och mergad till main. F-69 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-17 och F-70, §§2, 4–5. V1-arkitekturen §§20–23, 30. Branch `task/e17-f70`.

**Mål** · Ta emot framsteg, hinder och färdigrapport via registrerade verktyg. Spara händelsen före kvittens. Koppla granskning och korrigering till rätt task, session, kriterium och SHA.

**Berör** · [`worker_report_service.py`](src/orchestrator/application/worker_report_service.py), [`task_review_service.py`](src/orchestrator/application/task_review_service.py), [`task_changes_service.py`](src/orchestrator/application/task_changes_service.py)

**Arbetsinstruktion för Codex**

Inför verktyg för framsteg, hinder och färdigrapport. Validera projekt, avsändare, tilldelningsrevision, rapport-ID, testresultat, ändrade filer och commit. Spara före svar och väck Coordinatorn.

Bind granskningen till verklig diff och aktuella SHA. Skicka en eventuell korrigering med kriterium till rätt Worker. Samma ID med annat innehåll kräver avstämning.

V2-schema 4 lagrar rapport-ID, run, innehåll och kontrollsumma med köhändelse i samma transaktion. Verifiera tappad kvittens, rätt session vid korrigering, ändrad diff och separat granskning av ny SHA enligt docs/runtime/F-70.md.

**Verifiering** · Prov F med omstart före kvittens, upprepad rapport, manipulerad avsändare och en korrigeringsrunda.

**Acceptanskriterier**

- [x] **F-70.A1** En färdigrapport utlöser en review och lämnar tasken öppen tills integration är verifierad.
- [x] **F-70.A2** En förlorad kvittens kan hämtas på nytt. Identisk rapport behandlas en gång och ändrat innehåll under samma ID nekas.
- [x] **F-70.A3** Fel session eller commit avvisas. Korrigering når ursprunglig Worker och kräver ny granskning av aktuellt underlag.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_project_review.py tests/test_project_delivery.py tests/test_project_slots.py tests/test_project_team.py tests/test_assignment_authority.py tests/test_project_host.py`. 64 godkända prov före och efter merge. [Rapport, avbrott och korrigering](docs/runtime/F-70.md). Ruff passerade. Verklig Codex-session återupptagen med ny granskning av f4c9df3. Två kvitterade rapporter.

Integration godkänner READY_FOR_REVIEW. Kontrollerat persistens före kvittens, fil- och SHA-bevis, skydd mot ändrad rapport samt ny granskning efter korrigering i samma Codex-session. Task förblir öppen inför integration. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `37d02e15214bc80949be1ad95187a378e09f7e72` mot `f9046b9b0a092a709d66c6015414bc9de9cea166`. Merge `51782407cc921e8d5c792e27bac7aed4389653da`.

<a id="f-71"></a>
### Task F-71 · Leverera via intern integration till verifierad målbranch

**E-17 · Fas 17 · P0 · Done** · TeamPlayer Task-ID `7de194b0-074d-4516-a1d5-2fa55f1b61f3`

**Beroenden** · F-70. E-16 ska vara verifierad och mergad till main. F-70 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-17 och F-71, §§2, 4–5. V1-arkitekturen §§8–10, 21, 24–28. Branch `task/e17-f71`.

**Mål** · Genomför intern Task → Epic-integration och slutlig PR → målbranch för en prov-epic. Ersätt fasta antaganden om `main` i Git, review, leverans och recovery med verifierad målbranch.

**Berör** · [`task_merge_service.py`](src/orchestrator/application/task_merge_service.py), [`epic_integration_service.py`](src/orchestrator/application/epic_integration_service.py), [`coordinator_delivery_service.py`](src/orchestrator/application/coordinator_delivery_service.py), [`git.py`](src/orchestrator/adapters/git.py)

**Arbetsinstruktion för Codex**

Anslut Coordinatorns beslut till den interna tjänsten. Integrera godkänd task i epic och leverera via PR till projektets registrerade målbranch. Inventera fasta main-antaganden även i review, statusbevis och recovery.

Lås integration per repo och bind godkännande till exakta käll- och målcommits. Spara faktisk merge före test och synk. Övergång till Done kräver verifierad leverans på respektive nivå.

V2:s interna integration använder registrerad målbranch i MergeIntent, PR, slutreview, testbevis och återläsning. V1:s main-kontrakt kvarstår för V1. Kontrollera återtagning via operation och båda föräldrarna före synk. Se docs/runtime/F-71.md.

**Verifiering** · Prov F i isolerat repo med main och alternativ målbranch. Ändra bas efter review, bryt efter merge och kontrollera Git-föräldrar, test-SHA och board.

**Acceptanskriterier**

- [x] **F-71.A1** Ett riktigt testkort levereras via Coordinatorn med en aktiv Worker och två väntande. Ingen separat Integration-agent krävs.
- [x] **F-71.A2** Ändrad bas avvisar gammalt godkännande. Worker kan inte godkänna eller merga sitt eget arbete.
- [x] **F-71.A3** Båda målbrancherna får rätt verifierad leverans. Avbrott efter merge återupptar endast saknat steg och ger ingen dubbelmerge.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_project_integration.py tests/test_project_review.py tests/test_project_delivery.py tests/test_git_integration.py tests/test_project_team.py tests/test_project_slots.py`. 76 godkända prov före och efter merge. [PR-leverans och återtagning](docs/runtime/F-71.md). Ruff passerade. HerdrTests PR #1 är mergad på pilot/v2-e17-edgpq4. Verklig board visar Done. Lokal main provades med kontrollerade adaptersvar.

Integration godkänner READY_FOR_REVIEW. Granskad registrerad målbranch, V1:s riktning, taskens och epicens aktuella SHA, testbevis, PR och återläsning efter avbrott. Verklig GitHub-leverans till V2-pilotbranch och kontrollerat main-prov. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `17321c9bc85d68e11782f6eef2e98635fb829aa9` mot `60df72e3e4261ac6f870c0b7bfb83ffbe4e687a9`. Merge `89ba5f0603bc2fa53b95b017af7dd6ca7da637a9`.

<a id="e-18"></a>
## Epic E-18 · Planera arbete från samtalet

**Fas 18 · P0 · Done · 3/3** · TeamPlayer Epic-ID `103aa3b3-8e2d-4652-b380-a4483fe39075`

[Slutverifiering](docs/reviews/E-18-final.md) · [PR #18](https://github.com/johanLstang/HerdrCoordinator/pull/18) · `eb34b112271be3456638429aa5c4388251846926`.

**Resultat.** Låt användaren revidera en plan i samtalet och starta den utan att manuellt skapa kort.

**Förutsättningar och gräns.** E-17 ska vara verifierad på main. En egen prov-epic med nya kort i TeamPlayer-projektet HerdrCoordinator för skrivprov och en versionsmärkt plan. Högst ett aktivt uppdrag.

**Risk och åtgärd.** Timeout kan inträffa efter att ett kort skapats. Bevara skapandenyckel och läs tillbaka före återförsök.

**Källa och leverans.** [V2-plan](Implementationsplan-V2.md) §3 E-18. Branch `feature/epic-e18`. Gemensamma leveransvillkor gäller.

- [F-72](#f-72) Skilj statusfrågor, planrevisioner och körbeslut i samtalet
- [F-73](#f-73) Skapa eller återanvänd rätt TeamPlayer-kort utan dubbletter
- [F-74](#f-74) Gör en godkänd samtalsplan körbar och genomför första användarpiloten

### Epicacceptans

- [x] **E-18.A1** Statusfråga och utkast har inga skrivande sidoeffekter. Körbeslutet gäller en bestämd planrevision.
- [x] **E-18.A2** Befintliga kort återanvänds. Avbrott mellan två skapanden ger exakt den godkända uppsättningen kort och beroenden.
- [x] **E-18.A3** Första användarpiloten går från samtal till leverans. Analys har granskningsbevis utan tom commit.

<a id="f-72"></a>
### Task F-72 · Skilj statusfrågor, planrevisioner och körbeslut i samtalet

**E-18 · Fas 18 · P0 · Done** · TeamPlayer Task-ID `aee954c6-9c1e-4d8e-afc9-5d08197d76e6`

**Beroenden** · F-69, F-70, F-71. E-17 ska vara verifierad och mergad till main. Coordinator förbereder epic-branchen från aktuell main. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-18 och F-72, §§2, 4–5. V1-arkitekturen §§4–5, 18, 31. Branch `task/e18-f72`.

**Mål** · Skilj frågor, planförslag, ändringar och körbeslut åt. Läs projektinstruktioner, backlogg och aktuell board. Presentera resultat, acceptans, beroenden, filområden, verifiering och vad som kräver ett användarbeslut.

**Berör** · [`coordinator_control_service.py`](src/orchestrator/application/coordinator_control_service.py), [`contracts.py`](src/orchestrator/mcp/contracts.py), [`server.py`](src/orchestrator/mcp/server.py)

**Arbetsinstruktion för Codex**

Låt Coordinatorn läsa gällande instruktioner, backlogg och aktuell board. Presentera planutkast med mål, acceptans, ordning, beroenden, filområden, verifiering och saknade beslut.

Skilj en fråga från ett ändringsuppdrag. Spara planrevision lokalt och bind uttryckligt körbeslut till aktuell revision och projekt. Otydlig avsikt kräver precisering.

V2-schema 5 lagrar utkast, bas, projekt och körbeslut i plans. Panelen visar revisionens UUID. Återläs med status efter omstart. Se docs/runtime/F-72.md.

**Verifiering** · Prov C med statusfråga, nytt utkast, ändrat kriterium, gammalt körbeslut och godkänd revision. Räkna externa skrivningar.

**Acceptanskriterier**

- [x] **F-72.A1** Statusfråga skapar inga kort, agenter eller tilldelningar. Planutkast ändrar ingen boardstatus.
- [x] **F-72.A2** En ändring skapar ny identifierbar revision med uppdaterade kriterier och synlig fördelning.
- [x] **F-72.A3** Ett gammalt eller främmande beslut kan inte starta planen. Aktuell uttrycklig beställning ger ett spårbart körbeslut.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_conversation.py tests/test_project_delivery.py tests/test_project_review.py tests/test_project_slots.py tests/test_project_team.py tests/test_project_host.py`. 52 godkända prov före och efter merge. [Plansamtal](docs/runtime/F-72.md). Två revisioner på Pi, gammalt beslut avvisat och tre lediga platser. Noll skrivningar och idempotent beställning med testadapter.

Integration godkänner READY_FOR_REVIEW. Kontrollerat läsbegränsad planering, transaktion och kontextkontroll före beslut, migrering och STALE_PLAN i installerad panel. Ingen kortskrivning i F-72. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `b056b515cda7cc3cb59d4f8660d2c972ee87306d` mot `5a2124e110d8773b53467c85d66065dcb1de9281`. Merge `ee8a2f50df609d75e00efd74077a490eceb8edf4`.

<a id="f-73"></a>
### Task F-73 · Skapa eller återanvänd rätt TeamPlayer-kort utan dubbletter

**E-18 · Fas 18 · P0 · Done** · TeamPlayer Task-ID `d256623b-fb34-4f2d-ad7b-44e55b534efb`

**Beroenden** · F-72. E-17 ska vara verifierad och mergad till main. F-72 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-18 och F-73, §§2, 4–5. V1-arkitekturen §§6, 16, 30. Branch `task/e18-f73`.

**Mål** · Matcha befintliga kort eller skapa godkänd epic och tasks via TeamPlayer-adaptern. Spara planrevision, stabila skapandenycklar och återlästa UUID:n. Kontrollera ägare och versionsnummer före skrivning.

**Berör** · [`teamplayer_mcp.py`](src/orchestrator/adapters/teamplayer_mcp.py), [`teamplayer_correction.py`](src/orchestrator/adapters/teamplayer_correction.py), [`teamplayer_sync.py`](src/orchestrator/application/teamplayer_sync.py)

**Arbetsinstruktion för Codex**

Utöka adaptern för godkända planer. Matcha projekt och stabila ID:n, visa tvetydiga träffar och skapa bara saknade epics och tasks i beroendeordning. Läs tillbaka ägare, beskrivningar, acceptans och länkar.

Journalför avsikt, planrevision, skapandenyckel och UUID. Kontrollera get_me, Write och färsk version vid ändring. Ett avbrutet svar kräver avstämning före nytt försök.

V2-schema 6 journalför skapandenyckel, avsikt, återläst UUID och version i plan_cards. Automatisk omkörning får bara återanvända samma avsikt. Se docs/runtime/F-73.md.

**Verifiering** · Prov C i avgränsad TeamPlayer-board med befintligt kort, lika rubriker, versionskonflikt och svarsbortfall efter godkänd skrivning.

**Acceptanskriterier**

- [x] **F-73.A1** Godkänd plan ger exakt avsedda kort, prioriteringar, tilldelningar och beroenden i rätt projekt.
- [x] **F-73.A2** Upprepat körbeslut eller omstart efter delvis skapande ger inga dubbletter.
- [x] **F-73.A3** Oklart ägarskap, fel projekt eller versionskonflikt stoppar berörd skrivning utan att ersätta användarens ändringar.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_conversation.py tests/test_project_delivery.py tests/test_project_review.py tests/test_project_slots.py tests/test_project_team.py tests/test_project_host.py tests/test_plan_cards.py tests/test_teamplayer_writer.py tests/test_teamplayer_reader.py`. 150 godkända prov före och efter merge. [Kortregistrering](docs/runtime/F-73.md). Riktig TeamPlayer med simulerat svarsbortfall, befintliga ID:n, versionskonflikt och två kort utan dubbletter. Provdata arkiverade.

Integration godkänner READY_FOR_REVIEW. Granskat separat MCP-kapacitet, versions- och ägarkontroll, skapandeordning, atomiskt barnkvitto med förälderversion och verkligt svarsbortfallsprov. Ingen överskrivning av befintliga kort. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `1b46be4338eee919aae6e5b1b3d04f22d64a729c` mot `18c0bedd85bb859b03d8ecf72eccc6bcee6641b3`. Merge `ddeda16196909b0334d22eff6d9fba9b6880e9ff`.

<a id="f-74"></a>
### Task F-74 · Gör en godkänd samtalsplan körbar och genomför första användarpiloten

**E-18 · Fas 18 · P0 · Done** · TeamPlayer Task-ID `40b200be-9a50-4fb6-b46f-fc8e74075815`

**Beroenden** · F-73. E-17 ska vara verifierad och mergad till main. F-73 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-18 och F-74, §§2, 4–5. V1-arkitekturen §§13–15, 18–22. Branch `task/e18-f74`.

**Mål** · Översätt godkänd plan till körbara uppdrag. Stöd kod, tester, dokumentation och analys. En ren analys lämnar verifierbart underlag utan tom Git-commit. Definiera separat acceptans för leveranser utan kodändring.

**Berör** · [`task_start_service.py`](src/orchestrator/application/task_start_service.py), [`worker_prompt.py`](src/orchestrator/application/worker_prompt.py), [`worker_contracts.py`](src/orchestrator/domain/worker_contracts.py), [`teamplayer_evidence.py`](src/orchestrator/application/teamplayer_evidence.py)

**Arbetsinstruktion för Codex**

Översätt plan och återlästa kort till avgränsade Worker-uppdrag med källor, scope, verifiering och resultattyp. Skilj kod, tester, dokumentation och analys. Kör en task i taget från samtalet.

För en analys utan filändring krävs granskat resultat kopplat till kriterier och källrevision. Behåll full Git-grind för alla filändringar. En ren analys-epic kan leverera en granskad rapport i repot.

V2-schema 6 behålls. Arbetsposterna kopplar planrevision, källor och kriterier till uppdraget. Läsanalys sparar resultat, innehållsbevis och oberoende granskning utan commit. Se docs/runtime/F-74.md.

**Verifiering** · Prov C med ett nytt användaruppdrag från samtal till målbranch. Kontrollera fyra uppdragstyper och att analys inte skapar tom commit.

**Acceptanskriterier**

- [x] **F-74.A1** Användaren kan justera planen och beställa leverans utan manuell kortregistrering eller Python-ändring.
- [x] **F-74.A2** Kod, tester och dokumentation har verifierade commits. Analys utan diff har självständigt granskat resultat.
- [x] **F-74.A3** Otydligt scope blockerar berört uppdrag. Ett uttryckligt godkänt scope kan slutföras utan nya rutinbekräftelser.

**Delverifiering 2026-12-16** · [Provunderlag och återstart](docs/runtime/F-74.md). 184 godkända tester på task-branchen, ruff, offlinebygge och konfigurationskontroll. Lokalt prov med fyra Codex-sessioner, riktiga Git-merger och simulerade externa tjänster gav tre commits för filändringar, fyra mergecommits och en granskad analys. Två upprepningar utan ny publicering.

`uv run --locked pytest -q tests/test_conversation.py tests/test_project_delivery.py tests/test_project_review.py tests/test_project_slots.py tests/test_project_team.py tests/test_project_host.py tests/test_plan_cards.py tests/test_teamplayer_writer.py tests/test_teamplayer_reader.py tests/test_plan_execution.py tests/test_project_integration.py tests/test_assignment_authority.py`

**Beställning** · Operatören beställde revision d0369942-f815-41e7-a0ae-304b6e9a71a0 i samtalet 2026-12-16. Prov C i johanLstang/HerdrTests på pilot/v2-e18-edgpq4 från bb407213. Fyra separata provkort i HerdrCoordinator för kod, tester, dokumentation och analys.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_conversation.py tests/test_project_delivery.py tests/test_project_review.py tests/test_project_slots.py tests/test_project_team.py tests/test_project_host.py tests/test_plan_cards.py tests/test_teamplayer_writer.py tests/test_teamplayer_reader.py tests/test_plan_execution.py tests/test_project_integration.py tests/test_assignment_authority.py`. 184 godkända prov före och efter merge. [Prov C](docs/runtime/F-74.md). Beställd revision d0369942, fyra riktiga TeamPlayer-kort och [HerdrTests PR #2](https://github.com/johanLstang/HerdrTests/pull/2) på f998b024. Inga dubbletter efter upprepning. Separat analys med fem kriteriesvar.

Integration godkänner READY_FOR_REVIEW. Kontrollerat revisions- och projektbindning, Worker-behörigheter, hela commitkedjan, återläsning av kort och separat analysbeslut mot aktuell källrevision. Godkänd användarpilot i HerdrTests PR #2, identiskt resultat vid upprepning. Inga ändringar av HerdrTests main. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `9937ffefd7c57881572c5e68ecf84ca1cad4db18` mot `1e6178b6df35971f6b09c7ec1b93e58c9b3bbb93`. Merge `227117bb24a5dce044a16d9f305f48fc076ad22a`.

<a id="e-19"></a>
## Epic E-19 · Fördela tre samtidiga uppdrag utan kollisioner

**Fas 19 · P0 · Done · 3/3** · TeamPlayer Epic-ID `96afc44d-f985-444d-a3da-c5ab72552caf`

[Slutverifiering](docs/reviews/E-19-final.md) · [PR #19](https://github.com/johanLstang/HerdrCoordinator/pull/19) · `e02f9dfaa7669a580fc29457d1c53a576ef4156f`.

**Resultat.** Fördela tre oberoende uppdrag samtidigt och visa varför ett fjärde väntar. Integrera en ändring i taget.

**Förutsättningar och gräns.** E-18 ska vara verifierad på main. Tre verifierade Worker-platser och ett prov med fyra uppdrag. En aktiv epic i ett repo.

**Risk och åtgärd.** Isolerade worktrees kan ändå dela externa resurser. Reservera även kontrakt, scheman och testmiljöer.

**Källa och leverans.** [V2-plan](Implementationsplan-V2.md) §3 E-19. Branch `feature/epic-e19`. Gemensamma leveransvillkor gäller.

- [F-75](#f-75) Modellera överlappande filer, kontrakt och testresurser
- [F-76](#f-76) Reservera tre oberoende uppdrag atomiskt och visa kön
- [F-77](#f-77) Kontrollera faktisk diff och tilldela nästa uppdrag automatiskt

### Epicacceptans

- [x] **E-19.A1** Tre Worker-intervall överlappar. Det fjärde uppdraget väntar med rätt resurs och ägare som förklaring.
- [x] **E-19.A2** Konkurrerande schemaläggare och omstart ger varken dubbel ägare, delreservation eller fler än tre aktiva uppdrag.
- [x] **E-19.A3** Otillåtna ändringar stoppas. När resurser frigjorts startar nästa uppdrag automatiskt mot aktuell bas.

<a id="f-75"></a>
### Task F-75 · Modellera överlappande filer, kontrakt och testresurser

**E-19 · Fas 19 · P0 · Done** · TeamPlayer Task-ID `29b4f9ff-04fe-4a95-a7b8-0861e991be1a`

**Beroenden** · F-72, F-73, F-74. E-18 ska vara verifierad och mergad till main. Coordinator förbereder epic-branchen från aktuell main. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-19 och F-75, §§2, 4–5. V1-arkitekturen §§10, 17–18, 29. Branch `task/e19-f75`.

**Mål** · Modellera läs- och skrivområden för filer, kataloger, API-kontrakt, scheman, byggresurser och testmiljöer. Normalisera sökvägar. Okänt skrivområde kräver precisering eller exklusiv körning.

**Berör** · [`worker_contracts.py`](src/orchestrator/domain/worker_contracts.py), [`task_selection_service.py`](src/orchestrator/application/task_selection_service.py), [`task_scheduler_service.py`](src/orchestrator/application/task_scheduler_service.py)

**Arbetsinstruktion för Codex**

Inför deklarerade läs- och skrivområden per task. Normalisera vägar mot verifierad rot och ge API-kontrakt, scheman, byggresurser och testmiljöer stabila projektbundna nycklar.

Modellera läsning mot skrivning, katalogarv, namnbyten, borttagningar, genererade filer och länkar. Okänt skrivområde kräver precisering eller exklusiv körning. Redovisa blockerande resurs.

Resursdeklarationerna resources och exclusive ingår i planens uppdrag. V2-schema 6 sparar projektbundna nycklar och möjliga konflikter i befintligt plandokument. Äldre uppdrag behandlas exklusivt. Se docs/runtime/F-75.md.

**Verifiering** · Konfliktmatris för två läsare, läsare mot skrivare, syskonkataloger, katalog och barn, länk utanför roten samt delad testdatabas.

**Acceptanskriterier**

- [x] **F-75.A1** Två kompatibla läsare och oberoende skrivare tillåts. Överlappande skrivningar ger konkret konflikt.
- [x] **F-75.A2** Katalog, namnbyte och gemensam testmiljö kan inte kringgås med annan sökväg eller annat worktree.
- [x] **F-75.A3** Okänt område kan inte behandlas som riskfritt. Sökväg utanför roten nekas och vänteskälet kan visas.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_project_resources.py tests/test_conversation.py tests/test_plan_cards.py tests/test_plan_execution.py`. 52 godkända prov före och efter merge. [Resurskontroller](docs/runtime/F-75.md). Konfliktmatris med två worktrees, alias, katalogarv och skyddad rot. Samtidig produkttilldelning verifieras i F-76–F-77.

Integration godkänner READY_FOR_REVIEW. Kontrollerat fil- och katalogarv, namnbyte, testresurser i länkat worktree, länkbyte, projektgräns, förhandsvisning och exklusiv äldre plan. Ingen ökning av aktiv kapacitet i denna task. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `dc84d2cf30c4a4f6d0636cf285f0f6fe3495b3f6` mot `cfba96e3b7468b13cc169f4bfb31915ebf378df2`. Merge `ab4de5d43b3e6a2e7725890730fe3153802d3834`.

<a id="f-76"></a>
### Task F-76 · Reservera tre oberoende uppdrag atomiskt och visa kön

**E-19 · Fas 19 · P0 · Done** · TeamPlayer Task-ID `f5b44212-5c83-4817-8c3c-d9dd4db96fb6`

**Beroenden** · F-75. E-18 ska vara verifierad och mergad till main. F-75 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-19 och F-76, §§2, 4–5. V1-arkitekturen §§17–18, 29–30. Branch `task/e19-f76`.

**Mål** · Reservera task, Worker och alla berörda resurser i samma SQLite-transaktion. Kontrollera aktuellt boardläge före start. Visa konkret köorsak och välj nästa oberoende task enligt prioritet och beroenden.

**Berör** · [`task_scheduler_service.py`](src/orchestrator/application/task_scheduler_service.py), [`worker_slots.py`](src/orchestrator/application/worker_slots.py), [`store.py`](src/orchestrator/persistence/store.py), [`process_lock.py`](src/orchestrator/process_lock.py)

**Arbetsinstruktion för Codex**

Välj körbara tasks enligt plan, beroenden och prioritet. Kontrollera färsk board innan start. Reservera Worker, task och samtliga resurser i en transaktion med unik aktiv ägare.

Byt från pilotens exklusiva läge till tre samtidiga uppdrag först när konfliktkontrollen passerar. Visa köskäl och nästa oberoende val. Stäm av delvis startade uppdrag före frisläppning.

V2-schema 7 lägger till reservations och scheduling. Slot, task, körning och projektbundna resurser reserveras i en transaktion. Vid avbrott bevaras ägaren tills läget har stämts av. Se docs/runtime/F-76.md.

**Verifiering** · Prov D med två konkurrerande schemaläggare, fyra tasks, tre Workers och ett avbrott mellan reservation och start. Kontrollera SQLite efter omstart.

**Acceptanskriterier**

- [x] **F-76.A1** Tre oberoende uppdrag kör samtidigt och det fjärde väntar med rätt resurs och ägare.
- [x] **F-76.A2** Konkurrerande processer ger inga dubbla ägare, delreservationer eller fler än tre aktiva uppdrag.
- [x] **F-76.A3** Efter avbrott finns en avstämningsbar reservation. Ändrad tilldelning på boarden hindrar fortsatt start.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_project_batch.py tests/test_project_resources.py tests/test_project_slots.py tests/test_project_delivery.py tests/test_project_team.py tests/test_project_host.py tests/test_assignment_authority.py`. 88 godkända prov före och efter merge. [Prov D](docs/runtime/F-76.md). Tre Codex-turer överlappade 21,86 s med D väntande på pending.py. Lokal testplan, simulerad board och GitHub. Separata SQLite-processer tävlade om task, Worker och resurs.

Integration godkänner READY_FOR_REVIEW. Verifierat migrationssteg 7, transaktionsgräns, resursägare, upprepade öppningar av SQLite, omkontroll av tilldelning och tre verkliga överlappande Codex-turer. F-77 ansvarar för automatisk integration och fortsatt tilldelning. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `6304aed221e8d4a4858d812b936b8d8d86bdb6fb` mot `90403f41fc42ef5ddf1b75c1ecde83269f239bbf`. Merge `5aef69527f5c24c6ed943776fa56d320afa03a6e`.

<a id="f-77"></a>
### Task F-77 · Kontrollera faktisk diff och tilldela nästa uppdrag automatiskt

**E-19 · Fas 19 · P0 · Done** · TeamPlayer Task-ID `b067ed3f-517b-44c3-8428-f25f03bdff8d`

**Beroenden** · F-76. E-18 ska vara verifierad och mergad till main. F-76 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-19 och F-77, §§2, 4–5. V1-arkitekturen §§17, 20–21, 29. Branch `task/e19-f77`.

**Mål** · Kontrollera faktiskt ändrade filer mot reservationen före commit och integration. Kräv ny reservation vid utökning. Återkalla behörighet, bekräfta inaktivitet och tilldela nästa uppdrag automatiskt när granskning och leverans tillåter det.

**Berör** · [`worker_commit_service.py`](src/orchestrator/application/worker_commit_service.py), [`task_merge_service.py`](src/orchestrator/application/task_merge_service.py), [`task_cleanup_service.py`](src/orchestrator/application/task_cleanup_service.py), [`runtime_lifecycle_service.py`](src/orchestrator/application/runtime_lifecycle_service.py)

**Arbetsinstruktion för Codex**

Jämför verkliga filändringar mot reservationen före commit och integration. Låt Worker begära en utökning innan området växer. Kontrollera hela området igen vid ändrad bas.

Efter godkänd leverans ska gamla verktygsrättigheter återkallas och inaktivitet styrkas före frisläppning. Väck kön, kontrollera ny epicbas och tilldela nästa genomförbara task. Serialisera integrationer.

Resursplaner använder högst tre samtidiga Worker-sessioner och seriell integration. Valfria filer kräver path/extend i godkänd plan och request_extension före åtkomst. Granska om efter varje bassynk. Håll reservationen vid oklar inaktivitet. Se docs/runtime/F-77.md.

**Verifiering** · Prov D och G på Pi med samtidiga färdigrapporter, otillåtet namnbyte och fördröjd processavslutning. Kontrollera tider för start och release.

**Acceptanskriterier**

- [x] **F-77.A1** Otillåtna ändringar stoppas utan att lokalt arbete försvinner. Godkänd utökning registreras före användning.
- [x] **F-77.A2** Inget nytt uppdrag får samma skrivbehörighet förrän föregående bindning är avslutad. Två leveranser integreras i följd.
- [x] **F-77.A3** Uppdrag fyra startar automatiskt mot aktuell bas när både resurs och Worker är lediga. Gammal anslutning nekas.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_project_batch.py tests/test_project_resources.py tests/test_project_slots.py tests/test_project_delivery.py tests/test_project_team.py tests/test_project_host.py tests/test_assignment_authority.py tests/test_project_parallel.py tests/test_project_review.py tests/test_project_integration.py tests/test_plan_cards.py tests/test_plan_execution.py tests/test_conversation.py`. 135 godkända prov före och efter merge. [Prov D och G](docs/runtime/F-77.md). Tre samtidiga Codex-turer på Pi, fyra seriella leveranser mot färsk bas och oförändrat resultat vid upprepning. Simulerad board och PR i prov D.

Integration godkänner READY_FOR_REVIEW. Verifierat 135 tester samt separat Pi-prov D. Scopevalidering omprövar verkliga sökvägar, inaktivitet styr release och ny epicbas ger ny granskning. Kontrollerat avbruten synk, gamla anrop och att indexerat namnbyte bevaras. GitAdapter i manuell bootstrap. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `9be04fe401e32ee01dbed31a189ce702176775d1` mot `4ebfb140446ee9be16cf8053d4b5bf3a0b3f6819`. Merge `9baa451b856c4c6b6cf10977a4c03ed985cd9614`.

<a id="e-20"></a>
## Epic E-20 · Samla frågor, beslut och översikt

**Fas 20 · P1 · Done · 3/3** · TeamPlayer Epic-ID `2c08d96a-aee5-43da-b9ed-bd5bea33b5d3`

[Slutverifiering](docs/reviews/E-20-final.md) · [PR #20](https://github.com/johanLstang/HerdrCoordinator/pull/20) · `183d8f931f3b174267238280e8367e5c9d574b26`.

**Resultat.** Samla läge, beslut och Worker-frågor i Coordinatorns samtal även när andra uppdrag fortsätter.

**Förutsättningar och gräns.** E-19 ska vara verifierad på main. Två öppna frågor i skilda sessioner och ett oberoende uppdrag. En väntande Worker behåller sin logiska plats.

**Risk och åtgärd.** Ett kort svar kan höra till flera frågor. Kräv identifierbar mottagare och spara ordagrann text och kvittens.

**Källa och leverans.** [V2-plan](Implementationsplan-V2.md) §3 E-20. Branch `feature/epic-e20`. Gemensamma leveransvillkor gäller.

- [F-78](#f-78) Visa projektläge, köorsaker och verifierade resultat i samtalet
- [F-79](#f-79) Förmedla frågor och ordagranna svar till rätt Worker-session
- [F-80](#f-80) Bevara beslutslogg, paus och omplanering över omstart

### Epicacceptans

- [x] **E-20.A1** Översikten visar aktuella bevis, köskäl, öppna frågor och tidpunkt för senast bekräftade uppgifter.
- [x] **E-20.A2** Svaret 007 når endast rätt originalsession och är synligt med kvittens i review efter omstart.
- [x] **E-20.A3** Paus eller väntan på svar bevarar uppdraget. Oberoende arbete fortsätter och en fjärde Worker startas aldrig.

<a id="f-78"></a>
### Task F-78 · Visa projektläge, köorsaker och verifierade resultat i samtalet

**E-20 · Fas 20 · P1 · Done** · TeamPlayer Task-ID `6c241eb2-0189-45a7-ae91-499508cc42f9`

**Beroenden** · F-75, F-76, F-77. E-19 ska vara verifierad och mergad till main. Coordinator förbereder epic-branchen från aktuell main. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-20 och F-78, §§2, 4–5. V1-arkitekturen §§16, 28, 32–33. Branch `task/e20-f78`.

**Mål** · Visa aktuell epic, verifierade kriterier, Worker per task, framsteg, senaste observation, öppna frågor, kö och nästa åtgärd. Markera inaktuella uppgifter när en källa saknas.

**Berör** · [`coordinator_control_service.py`](src/orchestrator/application/coordinator_control_service.py), [`audit.py`](src/orchestrator/application/audit.py), [`reconciliation_service.py`](src/orchestrator/application/reconciliation_service.py)

**Arbetsinstruktion för Codex**

Sammanställ en läsande översikt från board, journal, Git och Herdr. Visa aktuell epic, verifierade kriterier, alla tre Workers, aktiv task, senaste framsteg, väntande beslut och nästa möjliga uppdrag.

Ange källa och tid för senaste lyckade observation när en källa saknas. Skilj bevakning från oavslutad effekt. Begränsa uppgifter till valt projekt och rätt samtal.

Status visar endast aktuell planrevision, projektets kort, journal, Git-bevis, Worker-läge och kö. Visa planen ger hela förslaget. Senaste lyckade observation hålls per källa i projektvärdens minne. Arbetsjournalen får valfri updated_at i UTC vid skrivning. Se docs/runtime/F-78.md.

**Verifiering** · Prov C och D med tre aktiva Workers, en köad task, avbrott i TeamPlayer och en främmande session. Jämför före och efter statusfrågan.

**Acceptanskriterier**

- [x] **F-78.A1** Frågan Vad pågår ger korrekta ägare, framsteg, köskäl och nästa åtgärd utan statusändringar.
- [x] **F-78.A2** Otillgänglig källa markeras med senaste bekräftade tid. Ett gammalt resultat visas inte som aktuellt.
- [x] **F-78.A3** Översikten innehåller varken hemligheter, ovidkommande projektdata eller felaktiga larm från passiva bevakningar.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_project_overview.py tests/test_conversation.py tests/test_project_team.py tests/test_project_host.py tests/test_project_batch.py tests/test_project_parallel.py tests/test_project_review.py tests/test_plan_execution.py`. 58 godkända prov före och efter merge. [Prov C och D](docs/runtime/F-78.md). Status under aktiv körning med tre Workers, vänteskäl och källbortfall utan skrivningar.

Integration godkänner READY_FOR_REVIEW. Kontrollerat läsande översikt och att journalen lämnas orörd. Pi-provet visade tre aktiva Workers, rätt köägare, senaste observation vid simulerat avbrott och 2/2 kriterier per uppdrag. Färskhetskontroll för Git och kort samt främmande session granskade. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `d252f54ab6bd73bc2dec23b077a3a87476fad39b` mot `67e562c5128cf1c953fefc950257689208b3d3aa`. Merge `dfefb2780d4b9ef693d46bd6f71088fa95b4324f`.

<a id="f-79"></a>
### Task F-79 · Förmedla frågor och ordagranna svar till rätt Worker-session

**E-20 · Fas 20 · P1 · Done** · TeamPlayer Task-ID `ad15b506-631c-47c6-80a9-a3e9ccb053f0`

**Beroenden** · F-78. E-19 ska vara verifierad och mergad till main. F-78 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-20 och F-79, §§2, 4–5. V1-arkitekturen §§20, 22–23, 30. Branch `task/e20-f79`.

**Mål** · Förmedla en Workers fråga till Coordinatorn med fråge-ID, uppdrag och kontext. Spara svar ordagrant, kontrollera mottagarens kvittens och exponera beviset för granskningen.

**Berör** · [`task_attention_service.py`](src/orchestrator/application/task_attention_service.py), [`task_resume_intent.py`](src/orchestrator/application/task_resume_intent.py), [`task_resume_service.py`](src/orchestrator/application/task_resume_service.py), [`task_review_service.py`](src/orchestrator/application/task_review_service.py)

**Arbetsinstruktion för Codex**

Knyt fråga till projekt, task-run, uppdrag, originalsession och fråge-ID. Visa sammanhang och efterfrågat beslut i Coordinatorns samtal. Be om precisering när flera mottagare är möjliga.

Spara ordagrant svar och unik svarshändelse före sändning. Kontrollera kvittens från rätt session och inkludera den i review. Stäm av okänt utfall före omsändning.

Worker använder NEEDS_INPUT och aktuellt rapport-ID. Kommandot svara <fråge-ID> <svar> sparar exakt text och en unik händelse i arbetsposten. Kvittensen styrks med trådhistorik före fortsättning och ingår i review. Ingen automatisk omsändning vid osäkert utfall. Se docs/runtime/F-79.md.

**Verifiering** · Prov E med två samtidiga frågor, texten 007, upprepat svar och avbrott före kvittens. Kontrollera mottagare och levererat resultat.

**Acceptanskriterier**

- [x] **F-79.A1** Ett tvetydigt svar hålls kvar. Ett preciserat svar når endast avsedd Worker i ursprunglig session.
- [x] **F-79.A2** Texten 007 inklusive båda inledande nollorna bevaras i svar, kvittens och granskat resultat.
- [x] **F-79.A3** Återstart och dubblett ger en bekräftad leverans. Fel session eller ersatt uppdrag får inget svar.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_project_input.py tests/test_project_overview.py tests/test_conversation.py tests/test_project_review.py tests/test_project_team.py tests/test_project_parallel.py tests/test_project_integration.py`. 46 godkända prov före och efter merge. [Prov E](docs/runtime/F-79.md). Två frågor, avbruten kvittens, återstart och 007 i rätt svar, fil och review.

Integration godkänner READY_FOR_REVIEW. Granskad mottagarkontroll, bevarad text och återläsning av kvittens i ursprunglig session, samt kontroll mot granskningen vid integration. Prov E verifierade 007 i guide.md efter återstart och bassynk. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `0216358642fd87ff6b0c99d61d99f892167aedf2` mot `5c7d001506755625776c22bc5913fdf76eee04d1`. Merge `8ec2311c58d9723859fe3db38ca251342e779cf9`.

<a id="f-80"></a>
### Task F-80 · Bevara beslutslogg, paus och omplanering över omstart

**E-20 · Fas 20 · P1 · Done** · TeamPlayer Task-ID `243edda2-2c20-46d7-bffc-34fb827e51a8`

**Beroenden** · F-79. E-19 ska vara verifierad och mergad till main. F-79 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-20 och F-80, §§2, 4–5. V1-arkitekturen §§17, 23, 28, 33. Branch `task/e20-f80`.

**Mål** · Spara beslut och återskapa läsbara loggar. Hantera paus, omplanering och återupptagning. Låt oberoende Workers fortsätta medan en fråga väntar.

**Berör** · [`audit.py`](src/orchestrator/application/audit.py), [`task_scheduler_service.py`](src/orchestrator/application/task_scheduler_service.py), [`task_resume_service.py`](src/orchestrator/application/task_resume_service.py), [`store.py`](src/orchestrator/persistence/store.py)

**Arbetsinstruktion för Codex**

Journalför beslut med aktör, tid, planrevision, fråga och berörda resurser. Återskapa läsbara loggar från SQLite. Låt användaren pausa, ändra planen och återuppta inom verifierat scope.

Parkering spärrar skrivning och behåller den logiska platsen för rätt session. Kontrollera resurser och aktuell revision vid återupptagning. Låt oberoende Workers fortsätta.

Schema 8 lägger till decisions med sekvens, UTC-tid, planrevision, aktör, valfritt task-ID och beslutsunderlag. AgentCoordinator/decisions/journal.json återskapas lokalt från SQLite. Paus håller platsen och stoppar verktyg. Omplanering gäller ordningen för ännu ej startade uppdrag i godkänt scope och kontrolleras med aktuell generation. Se docs/runtime/F-80.md.

**Verifiering** · Prov B och E med paus under pågående uppdrag, förlorad loggfil, omplanering och tre väntande Workers. Kontrollera nya tilldelningar.

**Acceptanskriterier**

- [x] **F-80.A1** Beslut och öppna frågor finns kvar efter omstart. Återskapad logg har samma ordning utan dubblering.
- [x] **F-80.A2** Pausad Worker kan inte skriva och dess plats återanvänds inte under frågan. Oberoende uppdrag kan slutföras.
- [x] **F-80.A3** Ändrad plan kräver aktuell bindning. Tre väntande Workers visar beslutskön utan att en fjärde startas.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_project_control.py tests/test_project_slots.py tests/test_project_input.py tests/test_project_overview.py tests/test_conversation.py tests/test_project_host.py tests/test_project_team.py tests/test_project_batch.py tests/test_project_parallel.py tests/test_plan_execution.py`. 61 godkända prov före och efter merge. [Prov B och E](docs/runtime/F-80.md). Paus, återstart, ny ordning, identisk beslutslogg samt fyra avslutade uppdrag i lokal klon på Pi.

Integration godkänner READY_FOR_REVIEW. Granskad transaktionsgräns i schema 8, privat logg, versionskontroll vid omplanering och spärrade verktyg. Pi-provet verifierade B före A, bevarat utkast, omstart med 21 återskapade poster, ny granskning vid basbyte samt fyra leveranser. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `6deab5b893fda552c9097d097218516a0ae7f354` mot `b68de3235dca964c6f98508522cb1d455822b789`. Merge `58a11be6e945705a61f4685e52b5f034ce68be4f`.

<a id="e-21"></a>
## Epic E-21 · Återställ efter avbrott och uppgradera säkert

**Fas 21 · P0 · Done · 3/3** · TeamPlayer Epic-ID `c96308cd-4322-4d99-9834-4962672b302d`

[Slutverifiering](docs/reviews/E-21-final.md) · [PR #21](https://github.com/johanLstang/HerdrCoordinator/pull/21) · `caeb19e05f2f0d5648a51372b98bddaf5acfe3a8`.

**Resultat.** Återställ projektet efter avbrott, bevara lokalt arbete och verifiera uppgradering och återgång.

**Förutsättningar och gräns.** E-20 ska vara verifierad på main. Isolerad driftmiljö, godkänt avbrottsfönster, separat backup och kopia av avslutad V1-state.

**Risk och åtgärd.** Upprepad extern effekt kan skada arbetet. Använd ursprunglig nyckel, avstäm först och återförsök bara saknat steg.

**Källa och leverans.** [V2-plan](Implementationsplan-V2.md) §3 E-21. Branch `feature/epic-e21`. Gemensamma leveransvillkor gäller.

- [F-81](#f-81) Stäm av projekt och återanslut befintliga sessioner utan dubbelstart
- [F-82](#f-82) Återhämta avbrutna operationer med samma nyckel och bevis
- [F-83](#f-83) Verifiera migrering, backup och återgång på Pi

### Epicacceptans

- [x] **E-21.A1** SSH-avbrott, Herdr-omstart och kontrollerad omstart av Pi:n återger rätt projekt, beslut och högst tre Workers.
- [x] **E-21.A2** Saknad session eller avvikande Git-läge stoppar berört arbete utan att ocommittade filer eller öppna frågor går förlorade.
- [x] **E-21.A3** Uppgradering och återgång har provats på kopior. V1-originalet är oförändrat och ingen V1-run adopteras.

<a id="f-81"></a>
### Task F-81 · Stäm av projekt och återanslut befintliga sessioner utan dubbelstart

**E-21 · Fas 21 · P0 · Done** · TeamPlayer Task-ID `09be2a35-5d81-4fe7-8baa-675fee2246e4`

**Beroenden** · F-78, F-79, F-80. E-20 ska vara verifierad och mergad till main. Coordinator förbereder epic-branchen från aktuell main. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-21 och F-81, §§2, 4–5. V1-arkitekturen §§11–13, 28–30. Branch `task/e21-f81`.

**Mål** · Stäm av projektlås, körningar, Worker-identiteter, slots, filreservationer, Git, Herdr och TeamPlayer före ny tilldelning. Vid dubbla eller saknade identiteter krävs riktad återställning.

**Berör** · [`reconciliation_service.py`](src/orchestrator/application/reconciliation_service.py), [`session_recovery_service.py`](src/orchestrator/application/session_recovery_service.py), [`terminal_restart.py`](src/orchestrator/application/terminal_restart.py)

**Arbetsinstruktion för Codex**

Kör läsande inventering före ny tilldelning. Jämför registrering, lås, board, Git-refs, lokala ändringar, processer, Codex-sessioner, Worker-platser och resursreservationer.

Skilj verifierad återanslutning från saknad eller tvetydig identitet. Visa nästa åtgärd per berörd resurs och stoppa berört arbete tills avvikelsen är löst. Adoptera inga okända processer.

Operatören godkände avbrottsfönstret 2026-12-16 och startar själv om Pi:n efter klartecken. SHA-256 för separat lokal V1-kopia verifierad. Panelkommandot stäm av läser projekt, roller, Git, reservationsjournal och kort. Avvikelse håller kvar arbete och platser. Se docs/runtime/F-81.md.

**Verifiering** · Prov B och H med återstart från underkatalog och worktree, dubbla startförsök, saknad session, ändrat HEAD och ocommittade filer.

**Acceptanskriterier**

- [x] **F-81.A1** Rätt projekt och levande sessioner hittas utan extra processer, uppdrag eller boardkort.
- [x] **F-81.A2** Saknad eller dubbel identitet blockerar berörd start med konkret återställningsväg.
- [x] **F-81.A3** Öppna frågor och ocommittade ändringar bevaras. En gammal reservation frigörs först efter säker avstämning.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_project_inventory.py tests/test_project_team.py tests/test_project_start.py tests/test_project_slots.py tests/test_project_host.py tests/test_project_delivery.py tests/test_project_control.py tests/test_project_input.py tests/test_project_batch.py tests/test_project_parallel.py`. 66 godkända prov före och efter merge. [Prov B och H](docs/runtime/F-81.md). Två extra startförsök och återstart med samma fyra Codex-sessioner, oförändrad ocommittad fil och öppen fråga. Simulerad board och PR.

Integration godkänner READY_FOR_REVIEW. Granskad projektidentitet, avstämning före tilldelning, bibehållna platser och osäker processidentitet. Två Pi-prov, inklusive omstart med ändrad fil och öppen fråga. 66 tester godkända på tasken. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `a94e244843adfbf57ac74cdb7572f7e3afd98158` mot `667f85dd168aab293a9260bf5790b50721250a9f`. Merge `1e52bbc376e541e8db823205ea71a8e2a0c35119`.

<a id="f-82"></a>
### Task F-82 · Återhämta avbrutna operationer med samma nyckel och bevis

**E-21 · Fas 21 · P0 · Done** · TeamPlayer Task-ID `d709fe06-ca45-4430-b4be-7e9b1f164eb7`

**Beroenden** · F-81. E-20 ska vara verifierad och mergad till main. F-81 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-21 och F-82, §§2, 4–5. V1-arkitekturen §§27–30, 33. Branch `task/e21-f82`.

**Mål** · Prova avbrott före och efter start, kvittens, kortskapande, commit, rapportsvar, merge och statussynk. Återförsök enbart återstående steg. Bevara ocommittade filer och obesvarade frågor.

**Berör** · [`operation_recovery_service.py`](src/orchestrator/application/operation_recovery_service.py), [`journal.py`](src/orchestrator/application/journal.py), [`teamplayer_sync.py`](src/orchestrator/application/teamplayer_sync.py), [`coordinator_delivery_service.py`](src/orchestrator/application/coordinator_delivery_service.py)

**Arbetsinstruktion för Codex**

Bygg en avbrottsmatris före och efter start, kvittens, kortskapande, commit, rapportsvar, merge och statussynk. Spara avsikt före effekt, verifiera verkligt resultat och fortsätt från första saknade steg.

Spela upp återhämtningen två gånger. Jämför ursprungliga nycklar, commits, kortversioner och svar. Okänt utfall får inte antas vara lyckat eller ge nytt uppdrag.
Avbrottsmatris och driftsteg finns i docs/runtime/F-82.md. work.state sparar kortversion, startavsikt, instruktionshash och commitunderlag. Osäker start behåller reservationen. Kontrollerad SSH och Herdr-omstart på Pi med lokala board- och PR-adaptrar.

**Verifiering** · Prov F och H med injicerade fel på båda sidor om varje effekt samt kontrollerat SSH-avbrott och Herdr-omstart i disponibel miljö.

**Acceptanskriterier**

- [x] **F-82.A1** Varje gräns har verifierat före- och efterfall med rätt återställningssteg.
- [x] **F-82.A2** Samma återförsök ger inga dubbla frågor, kort, sessioner, commits eller merges.
- [x] **F-82.A3** Lyckad merge med förlorad boardsynk återanvänder SHA och synkar endast saknat resultat. Osäkerhet syns utan falsk Done.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_project_recovery.py tests/test_project_integration.py tests/test_project_review.py tests/test_project_delivery.py tests/test_plan_cards.py tests/test_plan_execution.py tests/test_project_batch.py tests/test_project_parallel.py tests/test_project_input.py tests/test_project_control.py`. 87 godkända prov före och efter merge. [Prov F och H](docs/runtime/F-82.md). Ruff, build, SSH-återanslutning och separat Herdr-omstart med fyra återanslutna originalsessioner. Samma plan två gånger efter återhämtning, merge 3c016c0c bevarad. Lokala board- och PR-adaptrar. Oanvända trådar utan återläsning stannar i Attention.

Integration godkänner READY_FOR_REVIEW. Kontrollerat versionsvillkor, ägare och orkestrering, oförändrad nyckel och tråd vid avbrott, låst Git-träd, ref och index, återläst merge samt transaktionsgräns för kvittenser. Förändrad ägare vid fleruppdrag stoppar före dispatch. Osäker tråd lämnas spärrad. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `e90098f1d5af21265e6a5d4dd19de36d86350616` mot `c009287911adc236b06bd7aa900d8461e44f2b39`. Merge `92458e3f8b1ab823d706450ead709ae5355a66b5`.

<a id="f-83"></a>
### Task F-83 · Verifiera migrering, backup och återgång på Pi

**E-21 · Fas 21 · P0 · Done** · TeamPlayer Task-ID `c0bc785d-c23f-4dc3-aa0a-5392a55d76d3`

**Beroenden** · F-82. E-20 ska vara verifierad och mergad till main. F-82 ska vara verifierad i epic-branchen. **Klar** · Integrerad och verifierad i epic-branchen.

**Kravkälla** · Implementationsplan-V2.md §3 E-21 och F-83, §§2, 4–5. V1-arkitekturen §§11, 28, 32–33. Branch `task/e21-f83`.

**Mål** · Verifiera hela uppgraderingskedjan för schema och profiler. Prova uppgradering av en kopia av avslutad V1-state, verifierad backup och återgång med originalversionen. Dokumentera drift, diagnostik, stopp och återstart.

**Berör** · [`store.py`](src/orchestrator/persistence/store.py), [`config.py`](src/orchestrator/config.py), [`session_recovery_service.py`](src/orchestrator/application/session_recovery_service.py), [`pin_codex.py`](src/orchestrator/pin_codex.py)

**Arbetsinstruktion för Codex**

Verifiera versionskedjan på kopia av avslutad V1-databas med schema 3. Prova kontrollerat stopp, backup, återläsning, uppgradering, profilkontroll och återgång med V1. Dokumentera driftstegen och återställningsbeslut.

Behåll originalet orört. Avvisa okända scheman och pågående V1-körningar. Planera verklig Pi-omstart i avgränsat godkänt fönster med åtkomst till återställningsväg.

**Avbrottet löst 2026-12-16** · Pi-omstart 2026-12-16 verifierad med ändrat boot-ID. Samma projektägare och fyra originalsessioner, två återanslutningar utan dubbla processer, tre Worker-platser, bevarat utkast och fråga, två rapporter och oförändrade Git-refs. V1-originalet oförändrat efter verifierad återgång. Herdr, Codex, SQLite och Git var verkliga, planförslag, TeamPlayer och PR i provet var lokala adaptrar.

**Förprov** · [Driftguide och bevis](docs/runtime/F-83.md). Ruff, build och 71 tester godkända på task-branchen. Inga senare tasks plockas före E-21:s main-integration.

**Verifiering** · Prov H med scripts/offline_snapshot.py, Git- och SQLite-kontroller, ändrad profil, avbruten migrering och faktisk omstart. Kontrollera före- och efteridentiteter.

**Acceptanskriterier**

- [x] **F-83.A1** Backup kan återläsas med bevarade beslut, frågor, refs och verifierbara kontrollsummor. V1-originalets hash är oförändrad.
- [x] **F-83.A2** Okänt schema eller profilfel stoppar start. Inga V1-körningar övertas och återgången kan följas från driftguiden.
- [x] **F-83.A3** Efter Pi-omstart verifieras en projektägare, högst tre Workers och inga dubbla effekter.

**Verifierat 2026-12-16** · `uv run --locked pytest -q tests/test_project_upgrade.py tests/test_offline_delivery.py tests/test_coordinator_persistence.py tests/test_project_host.py tests/test_project_slots.py tests/test_session_recovery_profiles.py tests/test_pin_codex.py tests/test_project_inventory.py tests/test_project_team.py`. 71 tester passerade före och efter merge. Pi-omstart 2026-12-16 verifierad med ändrat boot-ID. Samma projektägare och fyra originalsessioner, två återanslutningar utan dubbla processer, tre Worker-platser, bevarat utkast och fråga, två rapporter och oförändrade Git-refs. V1-originalet oförändrat efter verifierad återgång. Herdr, Codex, SQLite och Git var verkliga, planförslag, TeamPlayer och PR i provet var lokala adaptrar. Se [prov H](docs/runtime/F-83.md).

Integration godkänner READY_FOR_REVIEW. Granskat avgränsning mot V1, läsande kontroll av terminalstatus och journal, avbruten SQLite-migrering, profilfel, återgång och verifierade sessioner efter Pi-omstart. Bootstrap via GitAdapter utan registrerad produkt-run. Granskad task `47e3e140a16ff6d6d8ab39327894feef84e71b34` mot `cd775f8fb60ebc5406ccf88bb049545b78e31dfa`. Merge `3c7221e1f6eaaac27e36854d74eba257bce172b5`.

<a id="e-22"></a>
## Epic E-22 · Kör användarprov och leverera V2

**Fas 22 · P0 · Planned · 0/3** · TeamPlayer Epic-ID `2b721c1d-aa61-4466-9e84-e6ac76c3994a`

**Resultat.** Leverera en installerbar V2, verifierad på Pi:n från första start till återställning i två oberoende projekt.

**Förutsättningar och gräns.** E-21 ska vara verifierad på main. Två separata provprojekt, rena installationer och godkänt publiceringsmål. Slutlig publicering utförs av Coordinator efter main-merge. Operatören godkände 2026-12-16 GitHub Releases i johanLstang/HerdrCoordinator för v2.0.0 efter slutverifiering och privata johanLstang/HerdrTestsV2 som andra provrepo vid sidan av HerdrTests.

**Risk och åtgärd.** En utvecklingsmiljö kan maskera saknade paketfiler. Prova fristående installation och återläs publicerade paket.

**Källa och leverans.** [V2-plan](Implementationsplan-V2.md) §3 E-22. Branch `feature/epic-e22`. Gemensamma leveransvillkor gäller. F-86 avser verifierat releaseunderlag. Efter taskens integration ansvarar Coordinator för publicering och slutlig nedladdningskontroll innan epicen kan bli Done.

- [F-84](#f-84) Bygg och installera en fristående V2-kandidat
- [F-85](#f-85) Kör hela användarprovet i två isolerade projekt och rätta avvikelser
- [F-86](#f-86) Verifiera releaseunderlag och publicera V2 efter main-merge

### Epicacceptans

- [ ] **E-22.A1** Samma installerade kandidat fungerar i två projekt utan utvecklingscheckout, manuella databasändringar eller pilotskript.
- [ ] **E-22.A2** Prov A–H, regression, rollkontroll och återställning är verifierade på relevant kandidat med sanerat underlag.
- [ ] **E-22.A3** PR, granskad merge, slutprov, tagg, nedladdade paket, kontrollsummor och verifierad återgångspunkt stämmer överens.

<a id="f-84"></a>
### Task F-84 · Bygg och installera en fristående V2-kandidat

**E-22 · Fas 22 · P0 · Planned** · TeamPlayer Task-ID `d0f4bab6-02d1-486b-a773-c000cb095619`

**Beroenden** · F-81, F-82, F-83. E-21 ska vara verifierad och mergad till main. Coordinator förbereder epic-branchen från aktuell main. **Körbar** · Ja, efter avstämning av miljön.

**Kravkälla** · Implementationsplan-V2.md §3 E-22 och F-84, §§2, 4–5. V1-arkitekturen §§34, 46, 49. Branch `task/e22-f84`.

**Mål** · Bygg och installera en versionsmärkt kandidat i separat miljö. Kontrollera att ny och befintlig projektkatalog fungerar utan utvecklingscheckout, manuella databasändringar eller importer från `tests/`.

**Berör** · [`cli.py`](src/orchestrator/cli.py), [`config.py`](src/orchestrator/config.py), [`pin_codex.py`](src/orchestrator/pin_codex.py), [`server.py`](src/orchestrator/mcp/server.py)

**Arbetsinstruktion för Codex**

Bygg versionsmärkt källpaket och wheel från låst miljö. Kontrollera paketets entrypoint, versioner, prompts, Git-hookar och driftfiler. Installera samma kandidat i separat miljö utanför utvecklingsrepot.

Kör första start och återanslutning för ny och befintlig katalog. Verifiera att kompositionen inte importerar tests eller förutsätter privata pilotfiler. Dokumentera installationskommandon och kontrollsummor.

**Verifiering** · Prov A och B på Pi från ren miljö. Kontrollera uv.lock, pyproject.toml och paketinnehåll samt en avsiktligt ofullständig profil.

**Acceptanskriterier**

- [ ] **F-84.A1** Kandidatens versionsuppgifter och hash är spårbara till källcommit. Alla nödvändiga paketfiler finns.
- [ ] **F-84.A2** Ny och befintlig projektkatalog kan startas utan utvecklingscheckout, pilotskript eller direkt databasredigering.
- [ ] **F-84.A3** Saknad eller felaktig profil ger begripligt stopp utan nya tilldelningar eller globalt klientbyte.

<a id="f-85"></a>
### Task F-85 · Kör hela användarprovet i två isolerade projekt och rätta avvikelser

**E-22 · Fas 22 · P0 · Planned** · TeamPlayer Task-ID `75e27bd3-946b-4bf4-b3bc-f6eef89e6597`

**Beroenden** · F-84. E-21 ska vara verifierad och mergad till main. F-84 ska vara verifierad i epic-branchen. **Körbar** · Nej, inväntar F-84.

**Kravkälla** · Implementationsplan-V2.md §3 E-22 och F-85, §§2, 4–5. V1-arkitekturen §§28, 32–33, 48. Branch `task/e22-f85`.

**Mål** · Kör provmatrisen nedan på Pi:n. Spara sanerade resultat, verkliga commit-ID:n, resursmätningar och operatörens bedömning av samtalsflödet. Åtgärda konstaterade fel och kör om berörda fall.

**Berör** · [`coordinator_runtime_service.py`](src/orchestrator/application/coordinator_runtime_service.py), [`task_scheduler_service.py`](src/orchestrator/application/task_scheduler_service.py), [`reconciliation_service.py`](src/orchestrator/application/reconciliation_service.py)

**Arbetsinstruktion för Codex**

Kör A–H enligt Implementationsplan-V2.md §5 på Pi med samma installerade kandidat i två isolerade lokala projekt med varsin prov-epic och skilda task-ID:n i TeamPlayer-projektet HerdrCoordinator. Bevara V1-piloten och använd egna prov-ID:n. Låt användaren ge uppdrag och svara i Coordinatorns samtal.

Spara sanerade provprotokoll, kandidatens hash, tidslinjer, resursmått, commits och operatörens bedömning. Rätta avvikelser inom scope, bygg ny kandidat vid kodändring och kör om berörda fall i båda projekten.

**Verifiering** · Verklig Herdr, Codex, TeamPlayer och Git. Redovisa varje prov, förväntat och faktiskt utfall, återtest och återstående hinder separat från simulering.

**Acceptanskriterier**

- [ ] **F-85.A1** Alla prov A–H är verifierade på relevant kandidat utan delade kort, rättigheter eller projektdata.
- [ ] **F-85.A2** Tidslinjen styrker tre samtidiga Workers, köad fjärde task, rätt 007-kvittens och endast en leverans efter avbrott.
- [ ] **F-85.A3** Operatörens bedömning och sanerade testbevis finns. Inget obligatoriskt prov kvarstår utan godkänt resultat.

<a id="f-86"></a>
### Task F-86 · Verifiera releaseunderlag och publicera V2 efter main-merge

**E-22 · Fas 22 · P0 · Planned** · TeamPlayer Task-ID `8a987253-0e1b-44b3-9da8-89c94bf42871`

**Beroenden** · F-85. E-21 ska vara verifierad och mergad till main. F-85 ska vara verifierad i epic-branchen. **Körbar** · Nej, inväntar F-85.

**Kravkälla** · Implementationsplan-V2.md §3 E-22 och F-86, §§2, 4–5. V1-arkitekturen §§24–28, 33, 46. Branch `task/e22-f86`.

**Mål** · Kör regression, säkerhetskontroller och återläsning av releasepaket. Genomför slutreview, PR, merge och slutprov. Publicera verifierad V2 med kontrollsummor, uppgraderingsguide och återgångspunkt.

**Berör** · [`__init__.py`](src/orchestrator/__init__.py), [`server.py`](src/orchestrator/mcp/server.py), [`coordinator_delivery_service.py`](src/orchestrator/application/coordinator_delivery_service.py)

**Arbetsinstruktion för Codex**

Förbered version, releaseanteckningar, installations- och återgångsguide. Kör låst regression, bygg, roll- och isoleringsprov, kontroll av hemligheter och återläsning i ren miljö. Jämför underlaget med den provade kandidaten.

Worker levererar reproducerbart underlag. Integration granskar och verifierar tasken. Coordinator utför därefter E-22:s PR, merge, slutprov, taggning, publicering och nedladdningskontroll. Dokumentera kvarvarande steg efter eventuellt avbrott.

**Verifiering** · Testa hela sviten, CLI och MCP-versioner, kontrollsummor, uppgradering och återgång. Efter main-merge upprepas relevanta prov på slutpaketen och faktisk release verifieras.

**Acceptanskriterier**

- [ ] **F-86.A1** Regressions- och behörighetsprov passerar. Ingen privat konfiguration eller provdata ingår i distributionen.
- [ ] **F-86.A2** Paket, instruktioner och verifierad återgångspunkt fungerar i ren miljö. Skillnader mot pilotkandidaten är avstämda och omprovade.
- [ ] **F-86.A3** Granskat releaseunderlag binder version, testresultat, hash och ansvarig roll. Förfarandet för publicering och avbruten publicering kan följas utan dubbelrelease.

## Kanbanöversikt

Ordningen omfattar både epics och tasks. Tasknumret i TeamPlayer räknar bara tasks. Körbarhet ska kontrolleras på nytt vid varje val.

| Ordning | ID | Namn | Epic | Prio | Status | Beroende | Körbar | Verifierat | TeamPlayer-ID |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | [E-14](#e-14) | Verifiera V2:s tekniska förutsättningar | — | P0 | Done | E-13 | — | 3/3 | 58e2c764-bc5c-42a2-97da-6ccb3da94a49 |
| 2 | [F-60](#f-60) | Prova fyra Codex-agenter och säkert uppdragsbyte på Pi | E-14 | P0 | Done | F-59 | — | 3/3 | 5c1ea45a-027b-4c7a-9759-1192e1ff2095 |
| 3 | [F-61](#f-61) | Filtrera arkiverade TeamPlayer-kort och pröva beroenden | E-14 | P0 | Done | F-60 | — | 3/3 | 87df6b74-f4f8-4ae2-947f-2cd599140b99 |
| 4 | [F-62](#f-62) | Fastställ behörigheter för Coordinator, intern integration och Workers | E-14 | P0 | Done | F-61 | — | 3/3 | fbe84446-06f9-4823-aa89-f6ba52f51b46 |
| 5 | [E-15](#e-15) | Starta och registrera valfritt projekt | — | P0 | Done | E-14 | — | 3/3 | d711ff1f-be6e-4181-b5ff-6e4fb1ff396c |
| 6 | [F-63](#f-63) | Hitta rätt Herdr-panel, Git-rot och registrering | E-15 | P0 | Done | F-60, F-61, F-62 | — | 3/3 | cee0fec7-f22d-42bf-8b8a-4c9128439b24 |
| 7 | [F-64](#f-64) | Guida Git-anslutning utan att skriva över filer | E-15 | P0 | Done | F-63 | — | 3/3 | e6609682-7d20-4376-a898-2e7aff926fe4 |
| 8 | [F-65](#f-65) | Registrera TeamPlayer och skydda AgentCoordinator-katalogen | E-15 | P0 | Done | F-64 | — | 3/3 | dcdb8186-3a55-465f-b14c-54cfd960eec9 |
| 9 | [E-16](#e-16) | Starta projektvärd och fyra agenter | — | P0 | Done | E-15 | — | 3/3 | c44a838f-fd2c-4f60-a17b-01ca6b70a859 |
| 10 | [F-66](#f-66) | Installera en ensam projektvärd med beständig händelsekö | E-16 | P0 | Done | F-63, F-64, F-65 | — | 3/3 | fd257b13-a217-4d03-a3c1-0d59f407987e |
| 11 | [F-67](#f-67) | Starta och återanslut Coordinator och tre väntande Workers | E-16 | P0 | Done | F-66 | — | 3/3 | bcb95aef-f64b-47a9-9324-fc29dbd27ea7 |
| 12 | [F-68](#f-68) | Skilj tre V2-platser från körningar och bevara V1-gränsen | E-16 | P0 | Done | F-67 | — | 3/3 | 9b9ba336-c741-4072-b183-b3c5c9686521 |
| 13 | [E-17](#e-17) | Leverera en befintlig task via Coordinatorn | — | P0 | Done | E-16 | — | 3/3 | 0c911319-e1bd-4c25-b6d6-4e26c7938875 |
| 14 | [F-69](#f-69) | Tilldela ett befintligt testkort och verifiera startkvittensen | E-17 | P0 | Done | F-66, F-67, F-68 | — | 3/3 | 0e6c0698-ad38-4bd7-ad67-de457a37b7ed |
| 15 | [F-70](#f-70) | Kvittera Worker-rapporter och genomför korrigering i rätt session | E-17 | P0 | Done | F-69 | — | 3/3 | f4cb7c99-55a1-444b-b57b-425674fc53a9 |
| 16 | [F-71](#f-71) | Leverera via intern integration till verifierad målbranch | E-17 | P0 | Done | F-70 | — | 3/3 | 7de194b0-074d-4516-a1d5-2fa55f1b61f3 |
| 17 | [E-18](#e-18) | Planera arbete från samtalet | — | P0 | Done | E-17 | — | 3/3 | 103aa3b3-8e2d-4652-b380-a4483fe39075 |
| 18 | [F-72](#f-72) | Skilj statusfrågor, planrevisioner och körbeslut i samtalet | E-18 | P0 | Done | F-69, F-70, F-71 | — | 3/3 | aee954c6-9c1e-4d8e-afc9-5d08197d76e6 |
| 19 | [F-73](#f-73) | Skapa eller återanvänd rätt TeamPlayer-kort utan dubbletter | E-18 | P0 | Done | F-72 | — | 3/3 | d256623b-fb34-4f2d-ad7b-44e55b534efb |
| 20 | [F-74](#f-74) | Gör en godkänd samtalsplan körbar och genomför första användarpiloten | E-18 | P0 | Done | F-73 | — | 3/3 | 40b200be-9a50-4fb6-b46f-fc8e74075815 |
| 21 | [E-19](#e-19) | Fördela tre samtidiga uppdrag utan kollisioner | — | P0 | Done | E-18 | — | 3/3 | 96afc44d-f985-444d-a3da-c5ab72552caf |
| 22 | [F-75](#f-75) | Modellera överlappande filer, kontrakt och testresurser | E-19 | P0 | Done | F-72, F-73, F-74 | — | 3/3 | 29b4f9ff-04fe-4a95-a7b8-0861e991be1a |
| 23 | [F-76](#f-76) | Reservera tre oberoende uppdrag atomiskt och visa kön | E-19 | P0 | Done | F-75 | — | 3/3 | f5b44212-5c83-4817-8c3c-d9dd4db96fb6 |
| 24 | [F-77](#f-77) | Kontrollera faktisk diff och tilldela nästa uppdrag automatiskt | E-19 | P0 | Done | F-76 | — | 3/3 | b067ed3f-517b-44c3-8428-f25f03bdff8d |
| 25 | [E-20](#e-20) | Samla frågor, beslut och översikt | — | P1 | Done | E-19 | — | 3/3 | 2c08d96a-aee5-43da-b9ed-bd5bea33b5d3 |
| 26 | [F-78](#f-78) | Visa projektläge, köorsaker och verifierade resultat i samtalet | E-20 | P1 | Done | F-75, F-76, F-77 | — | 3/3 | 6c241eb2-0189-45a7-ae91-499508cc42f9 |
| 27 | [F-79](#f-79) | Förmedla frågor och ordagranna svar till rätt Worker-session | E-20 | P1 | Done | F-78 | — | 3/3 | ad15b506-631c-47c6-80a9-a3e9ccb053f0 |
| 28 | [F-80](#f-80) | Bevara beslutslogg, paus och omplanering över omstart | E-20 | P1 | Done | F-79 | — | 3/3 | 243edda2-2c20-46d7-bffc-34fb827e51a8 |
| 29 | [E-21](#e-21) | Återställ efter avbrott och uppgradera säkert | — | P0 | Done | E-20 | — | 3/3 | c96308cd-4322-4d99-9834-4962672b302d |
| 30 | [F-81](#f-81) | Stäm av projekt och återanslut befintliga sessioner utan dubbelstart | E-21 | P0 | Done | F-78, F-79, F-80 | — | 3/3 | 09be2a35-5d81-4fe7-8baa-675fee2246e4 |
| 31 | [F-82](#f-82) | Återhämta avbrutna operationer med samma nyckel och bevis | E-21 | P0 | Done | F-81 | — | 3/3 | d709fe06-ca45-4430-b4be-7e9b1f164eb7 |
| 32 | [F-83](#f-83) | Verifiera migrering, backup och återgång på Pi | E-21 | P0 | Done | F-82 | — | 3/3 | c0bc785d-c23f-4dc3-aa0a-5392a55d76d3 |
| 33 | [E-22](#e-22) | Kör användarprov och leverera V2 | — | P0 | Planned | E-21 | — | 0/3 | 2b721c1d-aa61-4466-9e84-e6ac76c3994a |
| 34 | [F-84](#f-84) | Bygg och installera en fristående V2-kandidat | E-22 | P0 | Planned | F-81, F-82, F-83 | Kontrollera miljö | 0/3 | d0f4bab6-02d1-486b-a773-c000cb095619 |
| 35 | [F-85](#f-85) | Kör hela användarprovet i två isolerade projekt och rätta avvikelser | E-22 | P0 | Planned | F-84 | Nej | 0/3 | 75e27bd3-946b-4bf4-b3bc-f6eef89e6597 |
| 36 | [F-86](#f-86) | Verifiera releaseunderlag och publicera V2 efter main-merge | E-22 | P0 | Planned | F-85 | Nej | 0/3 | 8a987253-0e1b-44b3-9da8-89c94bf42871 |
