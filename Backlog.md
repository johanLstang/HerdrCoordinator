# HerdrCoordinator · Produktbacklogg

**V2** · [Prioriterad backlogg](Backlog-V2.md) med E-14–E-22 och F-60–F-86. Se [Kanbanöversikten för V2](Backlog-V2.md#kanbanöversikt) och [implementationsplanen](Implementationsplan-V2.md). Första kandidat är [F-60](Backlog-V2.md#f-60). TeamPlayer styr aktuell status och tilldelning.

## V1 · Levererad backlogg

HerdrCoordinator ska genomföra utvecklingsarbete från TeamPlayer till verifierad merge i `main` genom Codex-agenter i Herdr. V1 omfattar **13 epics och 59 tasks**, från grundplattform till recovery och härdad drift. Varje task är en avgränsad feature och ett möjligt Worker-uppdrag.

**TeamPlayer avstämt 2026-12-15.** E-01–E-13 och F-01–F-59 är Done. [PR #13](https://github.com/johanLstang/HerdrCoordinator/pull/13) mergades till `725d716`. [Release v1.0.0](https://github.com/johanLstang/HerdrCoordinator/releases/tag/v1.0.0) · [Slutverifiering](docs/reviews/E-13-final.md).

## Styrande underlag

| Referens | Dokument | Styr |
| --- | --- | --- |
| G | [Epic och Feature Guide](Epic%26Feature%20Guide.md) | Mallar, prioritet, körbarhet och krav på verifierbar leverans. |
| A | [Arkitektur och implementationsplan](Arkitektur%20och%20implementationsplan%20%E2%80%93%20Herdr%20-Codex%20Multi-Agent%20Workflow.md) | Komponenter, tekniska kontrakt, runtime och faser 1–13. |
| W | [Herdr Workflow](Herdr_Workflow.md) | Roller, worktrees, review, merge och Done. |

Hänvisningar som `A §35` och `W §25` avser numrerade avsnitt i dessa dokument. W styr ansvar och leveransregler; A styr teknik och fasordning. Backloggens kontraktsdetaljer är planeringsbeslut som konkretiserar underlagen och ska fastställas i angiven task. Externa API-namn fastställs först vid adapterverifiering.

## Mål omfattning och leveransgrindar

MVP gäller ett repository, en aktiv epic och maximalt två aktiva Workers. Coordinator äger projektet och `main`, Integration Agent äger en epic och Worker en task i eget worktree. Orchestratorn validerar kritiska operationer; Git, Herdr/Codex och TeamPlayer nås genom adaptrar. SQLite bevarar runtime medan TeamPlayer är primär källa för arbetsstatus när kopplingen finns.

| Grind | Efter epic | Resultat som måste visas |
| --- | --- | --- |
| Grundplattform | E-01 | Tjänstestart, beständig state och rollkontroll utan AI-automation. |
| Git och runtime | E-03 | Isolerade worktrees och verifierade verkliga Herdr/Codex-operationer. |
| Worker MVP | E-04 | En task till commit och READY_FOR_REVIEW, utan automatisk merge. |
| Taskintegration | E-05 | Review, korrigering och verifierad Task → Epic-merge. |
| Kanban och parallellitet | E-08 | TeamPlayer, två Workers, beroenden, Attention och samma-session-resume. |
| Första autonoma version | E-10 | Integration Agent och Coordinator driver hela epicflödet till main och nästa epic. |
| Robust drift | E-12 | Recovery, samtidighetsskydd, felhantering, audit och verifierad återställning. |
| V1-release | E-13 | [Driftinstruktion](docs/recovery/V1.md), pilotuppföljning, arkiv och verifierad release. |

Flera samtidiga epics, fler än två Workers, tasks över flera repositories, dynamisk scaling och automatisk konfliktlösning på epicnivå ligger utanför denna leverans. De ska få en separat backlogg om omfattningen senare utökas.

## Identiteter status och körbarhet

`E-01`–`E-13` är lokala epic-ID:n. `F-01`–`F-59` är lokala feature/task-ID:n med en task per feature. Varje lokal identitet är kopplad till det registrerade TeamPlayer-ID:t i sin beskrivning och Kanbanöversikten. Varje runtime-run får eget ID och varje ny körning eller korrigering behåller länken till tidigare historik.

**Backloggtasks bygger HerdrCoordinator.** Tasks och epics som körs genom systemet i integrationsproven har separata test-ID:n. Exempelvis får produktprovet i E-04 stanna i READY_FOR_REVIEW medan implementationstasken F-17 kan integreras och bli Done genom bootstrap-processen.

| Kanban | Betydelse |
| --- | --- |
| Planned | Planerad leverans; kan invänta beroende eller extern förutsättning. |
| Active | Bekräftat arbete eller review/fix/merge. |
| Attention | Extern input eller åtgärd krävs; orsak och nästa åtgärd sparas. |
| Done | Task: godkänd review, merge till epic och passerad integration. Epic: slutreview, merge till main och passerad slutverifiering. |

**Epics använder endast Planned/Active/Done.** Planned betyder ej påbörjad; Active sätts av Coordinator vid epicstart och senast när första tasken plockas. Påbörjade epics behåller Active genom implementation, review, korrigering, paus, blockerare och väntan på PR/main-integration/slutverifiering. Hinder dokumenteras separat och ger inte epicstatus Attention. Alla tasks Done räcker inte för epic-Done. Done kräver epicens fulla definition av Done nedan. Återöppning för nytt arbete dokumenteras och ger Active. Tabellen ovan används med samtliga fyra värden för tasks.

Coordinator läser epicens status/version med `list_epics` och skriver `update_epic_status(projectId, epicId, version, status)` med färsk version. API-status Pending mappar till Planned, InProgress till Active och Done till Done. Återläs och håll Kanbanrad överens med statusfältet. Synka epicbeskrivningen via en verifierad redigeringsväg; saknad sådan dokumenteras som separat textavvikelse. Vid versionskonflikt/okänt nätutfall återläs före retry; väntande synk dokumenteras och Git-merge upprepas inte. Interna EpicRun-faser mellan PLANNED och verifierad DONE visas som Active på boarden.

Körbarhet är separat från status. En task blir körbar när angivna beroenden är verifierade, krav och testförutsättningar finns och externa villkor är uppfyllda. Taskberoende inom samma epic kräver granskad integration i epic-branchen. Beroende på tidigare epic kräver dess verifierade merge till `main`. Varje epic efter E-01 kräver föregående epic Done; detta gäller samtliga tasks i epicen utöver deras uttryckliga taskberoenden.

Interna tasktillstånd följer A §§15–16: `PLANNED`, `CLAIMED`, `STARTING` motsvarar Planned; `WORKING`, `READY_FOR_REVIEW`, `REVIEWING`, `CHANGES_REQUESTED`, `APPROVED`, `MERGING` motsvarar Active; `BLOCKED`, `PARKED` motsvarar Attention; `DONE` motsvarar Done. W:s `ASSIGNING` är inget ytterligare Kanban-tillstånd.

## Gemensamma kontrakt och leveransregler

Dessa regler gäller varje epic och task och ska användas tillsammans med taskens egna kontrakt.

1. **Identitet och roll:** knyt varje operation till betrodd aktör, project/epic/task/run. Worker får rapportera egen task; Integration får styra egen epic; Coordinator får initiera epicintegration till main. Verktygsargument eller prompttext ger inte behörighet.
2. **Git och isolering:** epicbranch är `feature/epic-<epic-id>` och taskbranch `task/<epic-id>-<task-id>`. Varje aktiv branch har eget worktree under konfigurerad rot. Validera branch, path, ägarskap, rent arbetsläge och commits före kritiska operationer. Worktreeexemplen i källorna är inte verkliga paths för detta projekt.
3. **Persistens och sidoeffekter:** använd beständiga runs och operationsreferenser för start, review, merge, park/resume, synk och cleanup. Spara skapade resurser och kända resultat innan fortsatt automation. Ett agentpåstående eller Kanbanstatus ersätter inte Git-/runtimebevis.
4. **Review och merge:** review binds till task/epic-SHA respektive epic/main-SHA och aktuellt testunderlag. Ny kod eller bas kräver ny relevant verifiering. Leveransmerge görs med `--no-ff` genom Git Manager på rätt rolls begäran. Integration Agent synkroniserar epic → task genom separat Git-operation; Worker mergear aldrig.
5. **Slots och Attention:** reservera kapacitet före start och frigör först vid bekräftad parkering eller avslut. Max två aktiva Workers, med en Worker under E-04. BLOCKED/Attention utan bekräftad parkering bevisar inte att kapacitet är fri. Resume behåller session, branch och worktree och kräver ledig slot.
6. **Fel och verifiering:** ett fel efter utförd merge behåller faktisk merge-SHA och ej-Done-läge tills verifiering är klar. Nätfel efter lokal framgång återförsöker bara synk. Hemligheter hålls utanför repository, loggar och agentkontext. Tester använder temporära repositories eller testepics; simulerad adapter och verklig integration redovisas separat.

### Definition av Done för varje task

- [ ] Taskens numrerade acceptanskriterier är verifierade med sparat underlag.
- [ ] Relevant kod, schema, prompts och dokumentation är committade i taskbranch.
- [ ] Tasken är synkroniserad mot aktuell epic och har godkänd review för rätt commits.
- [ ] Tasken är mergad till epic-branchen och relevanta integrationstester passerar.
- [ ] Review-, test- och mergeunderlag är registrerade; statuskällan och Kanbanöversikten är uppdaterade.

### Definition av Done för varje epic

- [ ] Alla ingående tasks är Done och epicens numrerade acceptans är verifierad.
- [ ] Samlad build, tester och epicacceptans passerar på aktuella commits.
- [ ] Coordinator har öppnat epicens PR och genomfört samt sparat slutreview mot aktuell main.
- [ ] Epicen är mergad till main och slutverifieringen passerar.
- [ ] PR, merge-SHA och verifiering är registrerade; statuskällan och Kanbanöversikten är uppdaterade.

## Bootstrap och praktisk arbetsgång

Utvecklingen av denna backlogg följer [Utvecklingsprocess.md](Utvecklingsprocess.md) och [AGENTS.md](AGENTS.md): en feature/task i taget, plockad i TeamPlayer före kodändring. Epics använder Planned/Active/Done och tasks Planned/Active/Attention/Done; registrera faktisk API-status vid behov. Varje epic slutgranskas via PR mot main. Produktens tester får använda två Workers enligt acceptansen utan att implementationsfeatures utvecklas parallellt.

Före full orkestrering utför ansvarig utvecklare Coordinator- och Integration-rollerna manuellt. Skapa epicbranch från aktuell main och taskbranches från epicen, arbeta i separata worktrees, granska och kör relevanta tester före merge. Registrera commits, review och testunderlag lokalt. Epicens byggda produktfunktion och arbetsprocessen för att bygga den behöver inte ha samma automationsgrad.

E-01 etablerar tjänsten, E-02 Git-automation, E-03 runtime, E-04 en Worker och E-05 taskreview. E-06 ansluter TeamPlayer. E-07 har servicebaserad scheduling; E-09 flyttar beslut till en långlivad Integration Agent. E-10 inför Coordinator-loopen. Före dessa leveranser används endast redan verifierade verktyg och dokumenterad manuell motsvarighet.

Backloggen är upplagd i TeamPlayer och epic/taskkopplingar, tilldelning, beskrivningar, prioriteringar, acceptans och taskberoenden har återlästs och verifierats. Dokumentöversikten synkas efter varje leverans. Uppläggningen ändrar inte de fortfarande overifierade implementationskriterierna.

## TeamPlayer koppling

**Projekt:** HerdrCoordinator. **Projekt-ID:** `d2ee4c75-7b80-465f-83ac-1750854a8e80`. **Utförare:** `blitterbot@gmail.com`. **Verifierat användar-ID:** `105f26a7-0648-438d-94fd-3260ac3af4ee`.

Samtliga 59 tasks har `executionOwnerKind=User` och det verifierade kontot som utförare. Skapandets valideringsansvar är också satt till detta användarkonto. Detta är administrativ tilldelning; kodgranskning och integration följer fortfarande agentrollerna i arbetsprocessen. TeamPlayers board epics har inget tilldelningsfält; kontot anges som ansvarigt i varje epicbeskrivning. De har ett verifierat status-/versionsfält och statusverktyget update_epic_status. Coordinator synkar epicstatus med denna backlogg utifrån faktiskt arbete, Git-/review-/testunderlag och senare EpicRun.

**Avstämning av epicstatus och beskrivningar (2026-10-07):** TeamPlayers statusfält är återlästa: E-01 Done, E-02 InProgress/Active och E-03–E-12 Pending/Planned. Efter MCP-uppdateringen har alla 12 epicbeskrivningar synkats via `update_epic_details(projectId, epicId, version, description)` med färsk version och exakt återläst text. Beskrivningarna har rätt epic-ID, status, scope, beroenden, acceptans och regler för Planned/Active/Done. E-01 har verifierad PR/main-leverans och tre uppfyllda kriterier; E-02 har F-05:s integrationsunderlag och ett uppfyllt kriterium. Det tidigare hindret med saknat redigeringsverktyg/HTTP 403 vid REST-läsning är löst genom MCP och kräver ingen REST-skrivning. Epicstatusarna är oförändrade och ingen implementationstask har startats.

Tasktypen är `Task`. Prioritet mappas `P0 → Critical`, `P1 → High`, `P2 → Medium`, `P3 → Low`. Kanbankolumnen Planned representeras av API-status Pending. Använd det verifierade API-kontraktet vid kommande statusändringar.

Varje task har en sammanhängande Codex-beskrivning med syfte, mål, scope, konkreta arbetssteg, förväntat beteende, tekniska krav, beroenden, källfiler, acceptans, testinstruktioner och leveransregler. De 168 taskkriterierna finns dessutom i TeamPlayers särskilda acceptansfält; epicernas 39 kriterier finns i denna backlogg.

Totalt 236 taskberoenden är registrerade. F-51 bygger på F-50 och den verifierade main-leveransen av E-12. I E-01–E-12 representeras ett beroende på en föregående epic i TeamPlayer av beroenden till samtliga dess tasks. Detta är en startspärr som kompletteras med kravet på verifierad epicmerge till main i varje taskbeskrivning; task-Done ensam bevisar inte den main-mergen.

## Planeringsbeslut och externa förutsättningar

| ID | Beslut eller förutsättning | Leverans som fastställer eller verifierar |
| --- | --- | --- |
| D-01 | F-01 fastställer Python 3.12+, asyncio, Pydantic 2 och sqlite3. src/orchestrator, TOML, Hatchling, pytest och Ruff; versionslås i uv.lock och verifieringsmiljö Python 3.13. | Beslut dokumenterat i README; persistens levereras i F-02. |
| D-02 | F-04: en stdio-process per betrodd aktör; operatören/MCP-värden styr startkommando och extern skyddad JSON-profil med roll/project/epicrun/taskrun. Verktygsargument ger ingen behörighet. Worker får inte skriva profil, startkonfiguration eller databas. Filrättigheter isolerar inte samma OS-användare; runtime/shellgränser verifieras separat. | Lokal MCP-behörighet verifierad i F-04. Verklig sandboxisolering återstår i F-10/F-17; olösta nödvändiga gränser blockerar F-38. |
| D-03 | Slots reserveras från CLAIMED/STARTING och hålls genom review/fix tills bekräftad parkering eller avslut. Kanban Active är inte sloträknare. | F-15, F-28 och F-31–F-32. |
| D-04 | F-14: JSON schema/prompt/rapport version 1. READY_FOR_REVIEW/BLOCKED skiljs från E-03 WORKING-ACK. Legacy TASK/TASK_ID kräver verifierad sessions-/runidentitet; Git/testpåståenden verifieras i F-16. | F-14 och F-16. |
| D-05 | Epic → Task är en separat synkoperation enligt W §23. Leveransmerge går Task → Epic → main; synk utförs av Git Manager på Integration-rollens begäran. | F-07 och F-18. |
| D-06 | Run-, operations-, väntande synk- och epicreviewhistorik konkretiserar källornas runtime/recoverykrav. Backup/restore i F-50 kompletterar recovery med ett verifierbart driftprov. | F-02, F-25, F-39 och F-42–F-50. |
| X-01 | Installerad och åtkomlig Herdr/Codex-runtime och ett ofarligt testrepository. Start/resume/park/sandboxkapabiliteter fastställs i respektive verifieringstask; de krävs inte som förkunskap för F-10. | F-10–F-13. Credentials förvaras externt. |
| X-02 | Tillgänglig TeamPlayer MCP, projekt och särskild testepic med avsedd behörighet. ID:n, läs/skrivkontrakt, create/reopen och kommentaravstämning fastställs i verifieringstaskerna. | F-23–F-26 och F-39. |
| X-03 | Isolerad drift/testmaskin för process-, Herdr-, SSH- och maskinavbrott samt återställning. Pi används bara om den är vald målmiljö. | F-45 och F-50. |

Ett beroende vars externa förutsättning saknas behåller Planned tills start är möjlig. Om påbörjad automation behöver extern åtgärd används Attention med konkret orsak. Ingen ej verifierad API-förmåga eller miljö räknas som tillgänglig.

## Epicöversikt och leveransordning

| Ordning | Epic | Fas | Prioritet | Resultat | Beroende | Tasks |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | E-01 | 1 | P0 | Starta orchestratorn och bevara körningarnas tillstånd | Inget | F-01–F-04 |
| 2 | E-02 | 2 | P0 | Isolera och integrera arbete genom Git worktrees | E-01 Done på main | F-05–F-09 |
| 3 | E-03 | 3 | P1 | Starta och återanslut agentruntime genom Herdr | E-02 Done på main | F-10–F-13 |
| 4 | E-04 | 4 | P1 | Låt en Worker leverera en verifierbar task | E-03 Done på main | F-14–F-17 |
| 5 | E-05 | 5 | P1 | Granska korrigera och integrera en task | E-04 Done på main | F-18–F-22 |
| 6 | E-06 | 6 | P1 | Spegla arbetsflödet i TeamPlayer | E-05 Done på main | F-23–F-26 |
| 7 | E-07 | 7 | P1 | Genomför beroendestyrda tasks med två Workers | E-06 Done på main | F-27–F-30 |
| 8 | E-08 | 8 | P1 | Parkera blockerade tasks och återuppta samma arbete | E-07 Done på main | F-31–F-33 |
| 9 | E-09 | 9 | P1 | Låt en långlivad Integration Agent driva en epic | E-08 Done på main | F-34–F-37 |
| 10 | E-10 | 10 | P1 | Slutgranska integrera och välj nästa epic med Coordinator | E-09 Done på main | F-38–F-41 |
| 11 | E-11 | 11 | P1 | Återhämta körningar efter avbrott och omstart | E-10 Done på main | F-42–F-45 |
| 12 | E-12 | 12 | P0 | Härda orchestrering och gör drift spårbar | E-11 Done på main | F-46–F-50 |
| 13 | E-13 | 13 | P0 | Stabilisera och avsluta V1 | E-12 Done på main | F-51–F-59 |

Ordningen mellan epics är sekventiell enligt faserna och implementationen sker en task i taget. Oberoende tasks kan väljas efter en dokumenterad blockerare utan att kringgå beroenden. Parallella Workers förekommer i produktens verifieringsscenarier enligt den berörda featurens acceptans.

## Epic E-01 Starta orchestratorn och bevara körningarnas tillstånd

**Fas:** 1. **Prioritet:** P0. **Kanban-status:** Done. **TeamPlayer Epic-ID:** `0da5c7c4-6e29-475e-aeb6-ce887f3864db`.

**Körbar:** Levererad — PR #1, main-merge och slutverifiering är genomförda. **Beroende:** Inget.

**Källa:** A §§4.4, 11–16, 31–35, 49–50; W §§4, 13–15, 35, 39–40.

### Resultat och omfattning

Operatören kan starta en lokal tjänst, konfigurera ett projekt och bevara epic-, task- och reviewinformation utan AI-automation.

**Ingår:** Python-projekt, konfiguration, SQLite, domänmodeller, övergångsregler, loggning och ett lokalt MCP-skal med rollkontroll. **Utanför:** Git-sidoeffekter, Herdr-sessioner och externa TeamPlayer-anrop.

**Gemensamma regler:** tillämpa samtliga sex kontrakt ovan och de ingående taskernas förvillkor. **Risk och beslutspunkt:** D-01 och D-02 avgör lagringsbas och hur ett anrop knyts till en betrodd roll; besluten levereras i F-01 respektive F-04.

### Tasks och beroenden

| Task | Leverans | Taskberoenden utöver epicens beroende | Prioritet |
| --- | --- | --- | --- |
| F-01 | Starta ett konfigurerbart Python-projekt | Inget | P0 |
| F-02 | Spara runs och reviewhistorik i SQLite | F-01 | P0 |
| F-03 | Validera task och epic genom explicita tillstånd | F-02 | P0 |
| F-04 | Exponera lokala MCP-kontrakt med betrodda roller | F-03 | P0 |

### Epicacceptans

- [x] **E-01.A1:** Tjänsten startar från dokumenterad konfiguration och en andra start bevarar tidigare runs.
- [x] **E-01.A2:** EpicRun, TaskRun och Review kan läsas efter omstart med samma relationer och identiteter.
- [x] **E-01.A3:** Ogiltiga övergångar och otillåtna rollanrop avvisas utan ändrad state.

Epicen följer dessutom den gemensamma definitionen av Done. Acceptansen verifieras genom taskernas underlag och ett samlat prov av epicens resultat.

**Samlad verifiering E-01 (2026-10-07):** Epiccommit `d37fcfdffbac09677ab4a68df16302a770fcec16` mot main `7d1f832fee14ad43c7bec6e618c06da0684fbc78`. 64 pytesttester, Ruff, diffkontroll, wheel/sdist-build och CLI --check passerar. A1/A2: två riktiga MCP-serverstarter mot samma SQLite-fil och återläsning av epic/task/reviews. A3: otillåtna stateövergångar, stale approval, roll/scope och rollinjektion avvisas utan stateändring. E-01 blir Done först efter PR, main-merge och slutverifiering.

**Integrationshinder (2026-10-07):** GitHub-push av både main och epic samt main-retry med HTTP/1.1 avvisas av servern. Återläst fjärrläge är tomt trots verifierad push/admin-åtkomst. Lokal kod, commits och 64 passerade tester är bevarade. Coordinator ska återläsa fjärrläget, publicera branches, öppna den förberedda PR:n och genomföra aktuell review/main-merge/slutverifiering. Se [fullt granskningsunderlag och förberedd PR](docs/reviews/E-01.md). F-05 inväntar denna leveransgrind.

**Återupptagen integration (2026-10-07):** Fjärrläget återlästes som tomt före återförsök. Push av main och feature/epic-e01 lyckades utan force. Det tidigare serverfelet är löst; Coordinator öppnar PR och granskar/verifierar aktuell leverans mot main. F-05 inväntar fortfarande epicens main-grind.

**Slutleverans E-01 (2026-10-07):** [PR #1](https://github.com/johanLstang/HerdrCoordinator/pull/1), mergecommit `9cafb75c9136614b1c8ddf4c740fa7368c971d66`. Bootstrap Coordinator-review godkänd för epic `db8557db05207efc9f38ab729f987929e2d9c51a` mot main `7d1f832fee14ad43c7bec6e618c06da0684fbc78`. PR var mergeable/clean utan externa CI-checkar. Merge har två parents och bevarar task→epic-historiken. Slutverifiering på faktisk main: 64 pytesttester, Ruff, wheel/sdist-build och CLI --check passerar, exit 0. E-01.A1–A3 verifierade; publiceringshindret är löst.

### Task F-01 Starta ett konfigurerbart Python-projekt

**Epic/fas/prioritet:** E-01 / 1 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `9bc95f85-f05d-4842-b517-c1f8132c49ab`.

**Körbar:** Levererad — task/e01-f01 är granskad och integrerad i feature/epic-e01.

**Källa:** A §§4.4, 34–35, 49; W §§1–4. **Berör:** Projektstruktur, konfiguration, startkommando, loggning.

**Beroenden:** Inget. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Skapa minsta Python-paket, pyproject.toml, testkonfiguration och dokumenterad lokal start. Definiera validerad konfiguration för repository, worktree-rot, SQLite-path och workergräns. Dokumentera D-01 och versionsval; starta inga agenter.

**Resultat och kontrakt:** Konfiguration läses och valideras innan tjänsten gör sidoeffekter. Föreslagen bas är Python 3.12+, asyncio, Pydantic och sqlite3; F-01 ska fastställa valet. Loggar har operation, nivå och korrelations-ID. Hemligheter tas från extern konfiguration och maskeras.

**Acceptans**

- [x] **F-01.A1:** Givet giltiga paths startar tjänsten och rapporterar vald konfiguration utan credentials.
- [x] **F-01.A2:** Givet ogiltig workergräns, saknat repository eller otillåten worktree-rot avslutas start med begripligt fel innan externa operationer.
- [x] **F-01.A3:** Ett loggat konfigurationsfel exponerar inte en testhemlighet.

**Verifiering:** Lokal start i temporär konfiguration, felkonfigurationer och loggkontroll. Dokumentera installations- och startkommandon.

**Verifieringsunderlag F-01 (2026-10-07):** Python 3.13.14. `uv run --locked pytest`: 19 passerade, exit 0 (A1–A3). `uv run --locked ruff check .`: exit 0. `uv build`: wheel och sdist, exit 0. `uv run --locked herdr-coordinator --config herdr.example.toml --check`: exit 0. CLI-prov täcker riktiga temporära Git-repositories, ogiltiga workergränser/paths, symlänk till metadata, planterad hemlighet och SIGTERM. Inga externa agent- eller TeamPlayer-adaptrar körs. Bootstrap Integration-review godkänd för task `af84f4df958161649108a6f25a50252a97a604ad` mot epicbas `7d1f832fee14ad43c7bec6e618c06da0684fbc78`. Merge `7dc5d80e5e36c01f8b639fe0eb765b37580e600a` med --no-ff; 19 tester passerade efter merge, exit 0. TeamPlayer Done återläst. Epicen väntar på F-02–F-04 och main-integration.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

### Task F-02 Spara runs och reviewhistorik i SQLite

**Epic/fas/prioritet:** E-01 / 1 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `b555e011-5e55-4cae-8d14-9cdd57725e5c`.

**Körbar:** Levererad — integrerad i E-01 via 8e29ef2.

**Källa:** A §§11–14, 35; W §§19–20, 35. **Berör:** Domänmodeller, SQLite, schemaversion.

**Beroenden:** F-01. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera EpicRun, TaskRun och Review med fälten i arkitekturplanen, repositories och första schemaversionen. Lägg till beständiga operationer och externa referenser som senare start-, merge- och synkflöden behöver; definiera unika nycklar och UTC-tider.

**Resultat och kontrakt:** TaskRun hör till en EpicRun och Review till en TaskRun. Spara projekt/task-ID, branch, worktree, bas/aktuell commit, slot och runtime-ID; ännu okända externa ID:n får vara null. En aktiv task får inte ha två ägande runs. Schema initieras idempotent och relationer valideras.

**Acceptans**

- [x] **F-02.A1:** En sparad epic, task och två reviews läses tillbaka efter att databasanslutningen stängts och öppnats.
- [x] **F-02.A2:** Task utan giltig epic och dubbla aktiva runs för samma projekt/task avvisas utan partiellt sparade rader.
- [x] **F-02.A3:** Andra schema-initieringen behåller data; en okänd framtida schemaversion stoppas med tydligt fel.

**Verifiering:** Temporär SQLite-fil, relations- och transaktionstest samt återöppning med oberoende förväntade fält.

**Verifieringsunderlag F-02 (2026-10-07):** Python 3.13.14. `uv run --locked pytest`: 28 passerade, exit 0; `uv run --locked ruff check .` och `git diff --check`: exit 0. Provar återöppnad fil, två reviews, beständiga operationer/referenser, två separata anslutningar, saknad/felprojekterad parent, rollback efter injicerat fel, schemaomstart och framtida schema inklusive CLI-exit 3. Bootstrap Integration-review godkänd för task `0af2075da10e2bb949bc322bed247326245e4466` mot epic `3130e4e7cdfc62043f459c32760ed9a4622ccb09`. --no-ff-merge `8e29ef2c0ce052d63a70c327a121a4c60ba687bf`; 28 tester passerade efter merge. TeamPlayer Done återläst.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

### Task F-03 Validera task och epic genom explicita tillstånd

**Epic/fas/prioritet:** E-01 / 1 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `6ca76316-bff1-40e6-b57d-dd6407e449dd`.

**Körbar:** Levererad — integrerad i E-01 via 904a022.

**Källa:** A §§15–16, 24–27, 35; W §§13–15, 19–25, 35–37, 40. **Berör:** Domän, övergångsregler, persistens.

**Beroenden:** F-02. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera tasktillstånden och Kanban-mappningen samt en dokumenterad epic-livscykel. Knyt övergångar till förvillkor, aktör och beständigt event. Definiera återgång vid misslyckad start, review, merge eller verifiering utan att fabricera framgång.

**Resultat och kontrakt:** Task använder CLAIMED enligt planen och PARKED för bekräftad parkering. Epic skiljer aktiv körning, redo för review, ändringsbegäran, godkännande, merge och Done. DONE kräver verifierings- och mergeunderlag; epictillstånd är ett internt kontrakt som fastställs här.

**Acceptans**

- [x] **F-03.A1:** Alla dokumenterade tasktillstånd ger rätt av de fyra Kanban-statusarna.
- [x] **F-03.A2:** Direkt WORKING → DONE och epic-Done utan main-merge avvisas; befintlig state består.
- [x] **F-03.A3:** CHANGES_REQUESTED kan återgå till arbete och BLOCKED till PARKED; samma event återspelas utan dubbla övergångar.

**Verifiering:** Tabellstyrda övergångstest med både tillåtna och förbjudna händelser, beständig återläsning och felinjicerad transaktion.

**Verifieringsunderlag F-03 (2026-10-07):** 53 pytesttester passerade på Python 3.13.14. Ruff och diffkontroll passerar. Alla 12 tasktillstånd, review/fix, park/resume, exakta commitgrindar, ogiltig Done, fel roll/scope, eventkonflikt, replay efter omstart, schema 1→2 och rollback av state+event provas. Adapterfakta är avgränsade fixtures; verklig Git/runtime-verifiering levereras i senare epics. Bootstrap Integration-review godkänd för task `3c6ad089cab572e7b7df3ca61a6c81226666f4c8` mot epic `79329d02e602a23e7173bb0bb8a355f70632f816`. Merge `904a02273d97e4c2509291e7cd07c6b8ced70346` med --no-ff; 53 integrationstester passerade utan varningar. TeamPlayer Done återläst.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

### Task F-04 Exponera lokala MCP-kontrakt med betrodda roller

**Epic/fas/prioritet:** E-01 / 1 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `96cc0f5f-e737-4a19-897f-2419f690b2e0`.

**Körbar:** Levererad — integrerad i E-01 via d37fcfd.

**Källa:** A §§2, 4–5, 31, 50; W §§4, 11–12, 39–40. **Berör:** MCP, applikationstjänster, policy, loggning.

**Beroenden:** F-03. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Skapa lokalt MCP-skal och validerade anrops/resultatmodeller. Bind varje anslutning till registrerad roll, projekt och tillåten run enligt D-02. Publicera läsbar runtime-status och policykontroll; registrera muterande verktyg först när deras service finns.

**Resultat och kontrakt:** En rollsträng från prompt eller verktygsargument ger ingen behörighet. Worker får endast rapportera egen task; Integration får styra egen epic; Coordinator får styra projektets epics. Okända eller ännu oimplementerade operationer svarar strukturerat utan sidoeffekter. Logga beslut utan hemligheter.

**Acceptans**

- [x] **F-04.A1:** En registrerad Worker kan läsa tillåten egen runtime men inte utge sig för att vara Coordinator genom ändrade argument.
- [x] **F-04.A2:** Fel projekt/task eller oregistrerad anslutning avvisas före adapteranrop och databasändring.
- [x] **F-04.A3:** MCP-servern startar lokalt; okända operationer och valideringsfel ger dokumenterade felkoder.

**Verifiering:** Lokalt MCP-prov och serviceprov med inspelande adapterstubbar som visar att avvisade anrop ger noll sidoeffekter.

**Verifieringsunderlag F-04 (2026-10-07):** Python 3.13.14 och MCP SDK 2.3.0. `uv run --locked pytest`: 64 passerade, exit 0; Ruff och diffkontroll: exit 0. 11 MCP-prov omfattar riktig stdio-server som startas två gånger mot samma SQLite-fil, bibehållna epic/task/reviews, egen Worker-läsning, rollinjektion, fel scope, oregistrerad anslutning, okända/oimplementerade operationer, skyddad profil och sanerade fel/loggar. Avvisade anrop lämnar databasens ändringsräknare oförändrad; oregistrerad anslutning når inte ens runtime-läsning. Inga externa adaptrar finns eller körs i denna task. Runtime-sandboxprovet återstår i F-10/F-17. Bootstrap Integration-review godkänd för task `950771fc62fa79b213e858109109fa1f0c656fab` mot epic `8df53b4797549d0fa9aa619f19c04260bb3030c1`. --no-ff-merge `d37fcfdffbac09677ab4a68df16302a770fcec16`; 64 integrationstester, Ruff, build och CLI-check passerar efter merge. TeamPlayer Done återläst.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

## Epic E-02 Isolera och integrera arbete genom Git worktrees

**Fas:** 2. **Prioritet:** P0. **Kanban-status:** Done. **TeamPlayer Epic-ID:** `225cca70-7f09-4313-a020-52c8b0b7b069`.

**Körbar:** Levererad — PR #2 mergad och main slutverifierad; TeamPlayer Done version 16 återläst. **Beroende:** E-01 Done på main.

**Källa:** A §§8–10, 27, 36; W §§3–4, 6, 10, 23–26, 33, 40.

### Resultat och omfattning

Operatören kan skapa en epic och två task-worktrees, granska ändringar och integrera dem i rätt riktning med kontrollerad cleanup.

**Ingår:** Git Manager, identitets- och pathkontroll, worktree-skapande, diff, synkronisering och båda mergeoperationerna. **Utanför:** Automatiskt agentgodkännande, scheduling och automatisk konfliktlösning på epicnivå.

**Gemensamma regler:** tillämpa samtliga sex kontrakt ovan och de ingående taskernas förvillkor. **Risk och beslutspunkt:** Git kan ha ändrats mellan kontroll och merge. F-07 och F-08 måste kontrollera aktuella commits i samma skyddade operation; D-05 skiljer synkronisering från leveransmerge.

### Tasks och beroenden

| Task | Leverans | Taskberoenden utöver epicens beroende | Prioritet |
| --- | --- | --- | --- |
| F-05 | Skapa och återfinn epic och task worktrees | E-01 | P0 |
| F-06 | Leverera diff och aktuella Git fakta för granskning | F-05 | P0 |
| F-07 | Synkronisera task mot epic och integrera granskad task | F-06 | P0 |
| F-08 | Integrera godkänd epic till aktuell main | F-07 | P0 |
| F-09 | Avsluta Git resurser efter verifierad leverans | F-07, F-08 | P0 |

### Epicacceptans

- [x] **E-02.A1:** En epic och två separata tasks skapas från förväntade bascommits i ett temporärt repository.
- [x] **E-02.A2:** Tasks synkroniseras, verifieras och integreras med --no-ff; en godkänd epic integreras till main.
- [x] **E-02.A3:** Fel branch, smutsigt worktree, konflikt och otillåten riktning stoppar operationen utan dataförlust.

Epicen följer dessutom den gemensamma definitionen av Done. Acceptansen verifieras genom taskernas underlag och ett samlat prov av epicens resultat.

**Coordinator-handoff E-02 (2026-10-08):** Alla fem tasks är Done och 187 tester/Ruff/build passerar på F-09:s faktiska epicmerge. Main `7257907520961de115ef91b775af64d5502cf1bb` synkad via `7abd4b00e47fa8b4e245344ac14594f01e56b404`; README-EOF-konflikt löst med F-08/F-09-dokumentation bevarad. Ingen kod/test-/låskonfiguration ändrades vid synk. Den dåvarande PR/slutgrinden är nu genomförd enligt slutleveransen nedan. Se [epicreview](docs/reviews/E-02.md).

**Slutleverans E-02 (2026-10-08):** Alla fem tasks Done, egen acceptans 3/3, Coordinator-review APPROVED för epic `4c932a6d3ae0ae7602e385d326f2838918635445` mot main `7257907520961de115ef91b775af64d5502cf1bb`. Komplett diff 192536 bytes, SHA256 `6ed23635c19ade6a9046e6a64cc7896842b7bb0374d58482cdcf1b9a3320e3e1`. [PR #2](https://github.com/johanLstang/HerdrCoordinator/pull/2) mergad med två parents i `9beaf34ef4c77abc769ac5d0e9a201942ac95f1c`; exakt granskade parents och identisk godkänd tree återlästa. På faktisk mainmerge: 187 pytesttester, Ruff, diffkontroll, wheel/sdist-build och CLI --check passerar, exit 0. Lokala dokumentlänkar giltiga. TeamPlayer Done version 16 återläst; epicbeskrivning synkas separat med färsk version. Fortsätt E-03/F-10. Se [slutreview](docs/reviews/E-02.md).

### Task F-05 Skapa och återfinn epic och task worktrees

**Epic/fas/prioritet:** E-02 / 2 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `9974ec4e-453c-4498-8994-f14e119c6e2d`.

**Körbar:** Levererad — granskad och integrerad till E-02 via 5efca19.

**Källa:** A §§8–10, 30, 36; W §§3, 6, 10, 40. **Berör:** Git-adapter, paths, operationer, runreferenser.

**Beroenden:** E-01. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera create_epic_worktree och create_task_worktree via argumentbaserade subprocess-anrop. Kontrollera repository, ID-koppling, branch och normaliserad path. Spara skapade resurser och återanvänd dem endast om ägarskap och bas kan verifieras.

**Resultat och kontrakt:** Epic skapas från aktuell main; task från aktuell epic. Planerings-ID kan användas under bootstrap, externa ID:n efter anslutning. Paths hålls under konfigurerad rot. Upprepat anrop med samma identitet returnerar samma resurs; befintlig resurs med annan ägare ger fel.

**Acceptans**

- [x] **F-05.A1:** Epic och två tasks får egna branches/worktrees och rätt bas-SHA utan ändringar i main.
- [x] **F-05.A2:** Två likadana anrop ger en enda branch/worktree och samma referens.
- [x] **F-05.A3:** Path utanför roten, fel epic eller upptagen branch avvisas utan att befintligt arbete ändras.

**Verifiering:** Temporära Git-repositories och paths med mellanslag, traversal och befintliga worktrees.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Historisk blockerare, löst (2026-10-07):** E-01 är verifierad på epic-branchen men saknar PR/main-merge eftersom GitHub-push avvisas med Internal Server Error. F-05 har inte implementerats eller fått något task-worktree. Coordinator ansvarar för återläsning och E-01-integration enligt docs/reviews/E-01.md; först därefter återgår F-05 till Pending/Planned och kan plockas. Arbetsordningen ändras inte.

**Återställd för start:** TeamPlayer Pending återläst efter E-01 PR #1 och slutverifierad main-merge. Nästa steg: förbered feature/epic-e02 och task/e02-f05, kontrollera färsk version/tilldelning och plocka F-05.

**Implementerat kontrakt F-05:** WorktreeService är en intern service med betrodd Actor; Coordinator skapar epic och Integration tasks i sin registrerade epic. Planerings-ID:n/UUID:n ger deterministiska branches och paths under konfigurerad rot. Ny skapelse kräver ren aktuell källbranch och tillåten epicfas. Run och PENDING-operation sparas före Git; UUID-ägarmarkör i lokal Git-config verifieras tillsammans med repository/common-dir, path, branch och exakt bas. Samma intent återfinns efter avbrott; okända resurser adopteras inte. Saknad färdig resurs eller ändrad ofärdig bas ger avstämningsfel. Current_commit och SUCCEEDED sparas atomiskt. Git-arvsmiljö och hooks kan inte styra anropen. Ingen merge, cleanup eller agentstart ingår.

**Verifieringsunderlag F-05 (2026-10-07):** Python 3.13.14, Git 2.39.5. `uv run --locked pytest`: 88 passerade, exit 0; Ruff och diffkontroll: exit 0. 24 nya prov använder riktiga temporära Git-repositories och SQLite-filer: en epic/två tasks från aktuella baser, paths med mellanslag, replay efter omstart, ocommittat Worker-arbete, samtidiga identiska skapelser, fel roll/project/epic, upptagen branch/path, traversal/symlänk, avbrott före Git/efter branch/efter worktree/efter databasskrivningar för både epic och task, saknad/felägande resurs, ändrad mainbas, checkout-hook och otillåten scopeändring under slutreview. E-02.A1 är verifierat; A2/A3 återstår som samlad Git-integration i F-07/F-08. Bootstrap Integration-review godkänd för task `ff0cdc94adcc902eb5def3dcdd5bbc82c11b3150` mot epic `09624975e89acc7119daae1f6c7bf005eadf26d1`. --no-ff-merge `5efca19e574beb9970399ca52555e985e0d332ac`; 88 integrationstester, Ruff, diffkontroll och wheel/sdist-build passerar efter merge, exit 0. TeamPlayer Done återläst.

### Task F-06 Leverera diff och aktuella Git fakta för granskning

**Epic/fas/prioritet:** E-02 / 2 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `56e322eb-8902-4e39-92f0-66ed47224ee7`.

**Arbetsstart F-06 (2026-10-07):** TeamPlayer InProgress återläst. Bootstrap Integration verifierade konto, beroenden, ren epicbranch och bas `5cc0969c23be8a2c16300b33d76112d815bbcf06`. Worker arbetar i `task/e02-f06`, `.worktrees/task-e02-f06`. Det befintliga bootstrap-worktreet E-02 saknar WorktreeService-ägarskapsrecord och adopteras inte; task-worktreet skapades genom GitAdapter efter separata branch/path/baskontroller. Ingen parallell implementationstask startas.

**Körbar:** Levererad — granskad och integrerad i E-02 med --no-ff; TeamPlayer Done återläst.

**Källa:** A §§8, 20–22, 25, 36; W §§19–20, 31. **Berör:** Git-adapter, granskningsunderlag.

**Beroenden:** F-05. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera läsning av HEAD, commitexistens, branchinnehåll, arbetsläge, ändrade filer och diff mellan angivna baser. Returnera strukturerade fakta med task- och epic-SHA som review kan hänvisa till; implementera ingen merge.

**Resultat och kontrakt:** Underlaget skiljer commitdiff från ocommittade filer och innehåller verifierad repository/worktree-identitet. Stora diffar får inte tyst kapas som om hela ändringen granskats; redovisa begränsning och hur full diff hämtas.

**Acceptans**

- [x] **F-06.A1:** En känd commit ger rätt ändrade filer, diff och bas/current-SHA.
- [x] **F-06.A2:** En okänd commit eller branch från annat repository ger tydligt fel.
- [x] **F-06.A3:** Smutsigt worktree och ofullständig diff markeras så att underlaget inte kan godtas som färdig review.

**Verifiering:** Fixture-repository med flera branches, ocommittad fil, binär fil och diff över dokumenterad storleksgräns.

**Implementerat kontrakt F-06:** GitAdapter verifierar repository/common-dir, registrerad worktree/branch och fullständiga commit-ID:n. Immutable snapshot skiljer commitdiff, staged/unstaged och ospårade filer samt redovisar branchens basinnehåll, ändrade filer och binärpatch. Diffgräns 1 MiB (valbar 1 byte–64 MiB); hela outputens byteantal/hash och fullständigt argumentkommando bevaras även vid ofullständigt preview. GitReviewService binder underlaget till betrodd Integration/Coordinator och F-05-ägarskap, aktuell epic/main och source/target-SHA. Dirty, saknad bas, ändrat underlag eller ofullständig diff förhindrar reviewable. Ingen merge, approval, MCP-registrering eller schemaändring ingår. Underlaget är inte ett atomiskt lås; kommande integrationsoperationer måste återvalidera aktuella fakta.

**Första Worker-verifiering F-06 (2026-10-07):** Python 3.13.14, Git 2.39.5. `uv run --locked pytest`: 115 passerade, exit 0; `uv run --locked ruff check .`, diffkontroll och `uv build`: exit 0 (wheel/sdist). 27 nya prov använder riktiga temporära Git-repositories/worktrees och SQLite: exakta SHA/filer/diff/hash, främmande repository/branch/commit/blob, unsafe revisionsargument, binär- och specialfilnamn, rename, separata staged/unstaged/ospårade filer, diff över 1 MiB med verifierad full återhämtning, stale commit/bas, ändrad HEAD/epic/index/ägare, roll/scope, main-underlag, avstängd external diff/textconv/Git-miljö och oförändrat index. Acceptansen inväntar bootstrap Integration-review, Task → Epic-merge och integrationsverifiering.

**Review/fix F-06:** Bootstrap Integration återskapade en dold arbetsändring med assume-unchanged som Git-status inte visade. Worker korrigerar underlaget så assume-unchanged/skip-worktree i källa eller mål uttryckligen blockerar reviewable; submoduleändringar får inte döljas av diff.ignoreSubmodules. Tasken behåller Testing/Active genom loopen. Ny commit och verifiering krävs före godkännande.

**Korrigerad Worker-leverans F-06 (2026-10-07):** `uv run --locked pytest`: 119 passerade, exit 0, varav 31 Git-reviewprov; Ruff, diffkontroll och wheel/sdist-build passerar. Reviewfyndet är korrigerat och provat med riktiga assume-unchanged/skip-worktree-flaggor i källa/mål samt konfiguration som försöker dölja en committad gitlink. Nytt READY_FOR_REVIEW krävs för senaste commit; ingen approval eller Done registreras för första leveransens SHA.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Slutleverans F-06 (2026-10-08):** Bootstrap Integration-review godkänd för task `9765303e3faa42dfdbd2866328d09a4ba880d8ed` mot epic `5cc0969c23be8a2c16300b33d76112d815bbcf06`. Komplett slutdiff: 43625 bytes, SHA-256 `9678af05e7d3824a2e2fbc8619d8adcb9c031babc95f8b0dacb2cd6344e817e7`. Task → Epic --no-ff-merge `aa373bd7e9f4c8bec71d7a9482382432a5c4a5ce`; 119 pytesttester, Ruff, diffkontroll och wheel/sdist-build passerar på faktisk merge, exit 0. F-06.A1–A3 uppfyllda, TeamPlayer Done version 5 återläst. E-02 förblir Active med 1/3 egen acceptans; F-07 är nästa körbara task. Se [review och verifiering](docs/reviews/F-06.md).

### Task F-07 Synkronisera task mot epic och integrera granskad task

**Epic/fas/prioritet:** E-02 / 2 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `4bc70580-208a-4c06-a18a-2adce002a5f7`.

**Arbetsstart F-07 (2026-10-08):** TeamPlayer InProgress återläst, konto och beroenden verifierade. Worker använder `task/e02-f07` i `.worktrees/task-e02-f07` från epicbas `9a1118864c0db9b0ef9d376af5b59d09dbb75099`. Det äldre bootstrap-epicworktreet adopteras inte till produktens ägarskapsregister; GitAdapter används med verifierad branch/path/bas.

**Körbar:** Levererad — granskad och integrerad i E-02; TeamPlayer Done version 6 återläst.

**Källa:** A §§8–9, 21, 27, 36; W §§20, 23–25, 40. **Berör:** Git Manager, taskmerge, mergeunderlag.

**Beroenden:** F-06. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera sync_task_with_epic och merge_task_to_epic. Separera synkronisering till task från leveransmerge, kontrollera roll och commits och använd --no-ff vid leverans. Registrera operationens resultat även om efterföljande statusuppdatering misslyckas.

**Konkreta kontrakt F-07 / D-05:** Sync går Epic → Task och ogiltigförklarar äldre approval när underlaget ändras; leverans går Task → Epic med --no-ff. Beständig Operation sparas före Git och commit binds till operationens ID och exakta parents för återläsning efter avbrott. Minimal repo-låsning och SQLite skyddar orchestratorns kritiska sektion; samtidiga manuella Git-ändringar ger avstämningsfel. Tester körs som operatörskonfigurerat argv under betrodd Integration; faktisk exitkod och source/target-SHA sparas, utan rå output. Manuell registrerad review kan bara godkänna detta färska test-/Git-underlag. Merge litar inte på en agents tests_passed-flagga och sätter inte Done; fas 5/10 bygger vidare på dessa primitiver.

**Resultat och kontrakt:** Integration-rollen begär operationen; Worker mergear inte. Slutmerge kräver rent arbetsläge, godkännande och tester för exakt task-SHA och aktuell epic-SHA. Konflikt ger spårbar blockerare i task-worktree. Git-merge ensam sätter inte task till Done.

**Acceptans**

- [x] **F-07.A1:** Task B kan synkroniseras efter att task A integrerats; gamla godkännandet kan inte användas efter ändrad bas eller taskcommit.
- [x] **F-07.A2:** Godkänd task integreras med mergecommit; samma operation kan återläsas utan andra mergecommit.
- [x] **F-07.A3:** Fel roll, smutsigt arbetsläge eller konflikt blockerar leveransmerge och lämnar tasken ej Done.

**Verifiering:** Temporärt repository med två parallella tasks, konflikt, stale approval och avbrott efter Git-merge.

**Worker-leverans F-07 (2026-10-08):** GitIntegrationService levererar synk, verklig argv-testkörning, registrerad manuell review och skyddad leveransmerge. Repo-flock/SQLite, PENDING-intent, exakta commits, operationstagg/parents och idempotenta återläsningar ger recovery utan dubbel merge. Konflikter och dolda arbetsändringar bevaras/blockerar leverans; test-/reviewreportflagga kan inte ersätta verkligt underlag. Ingen Task Done eller automatisk reviewagent införs. `uv run --locked pytest`: 141 passerade, exit 0 (22 nya Gitintegrationsprov). Ruff, diffkontroll och wheel/sdist-build passerar. Git, SQLite och subprocess-testkommandon är verkliga; runtime-handoff är testfixtures och ingen verklig Codex-runtime påstås här. Acceptansen inväntar Integration-review, no-ff-merge och verifiering på epicen.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Slutleverans F-07 (2026-10-08):** Bootstrap Integration-review godkänd för task `c3929c07c49a8495b0d7bb5a77b6971c3831000a` mot epic `9a1118864c0db9b0ef9d376af5b59d09dbb75099`. Komplett reviewdiff: 56115 bytes, SHA-256 `442ce3a48316859d4ca69921009ee9073159a3a0acf2498722d245eb12bf3473`. --no-ff-merge `a6a59531aee67f0b2c963a86d946941ce5a6dabb`; 141 pytesttester, Ruff, diffkontroll och wheel/sdist-build passerar på faktisk merge, exit 0. F-07.A1–A3 uppfyllda, TeamPlayer Done version 6 återläst. E-02 är fortsatt Active med 1/3 egen acceptans; F-08 är nästa. Se [review och verifiering](docs/reviews/F-07.md).

### Task F-08 Integrera godkänd epic till aktuell main

**Epic/fas/prioritet:** E-02 / 2 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `a9c700e9-6200-4aa7-a19f-3b1535270e57`.

**Körbar:** Levererad — granskad/integrerad i E-02; TeamPlayer Done version 7 återläst.

**Arbetsstart F-08 (2026-10-08):** TeamPlayer InProgress version 2 återläst; utförare och beroenden verifierade. Bootstrap Worker i `task/e02-f08`, `.worktrees/task-e02-f08`, bas `1e4d9b329bb04a6a0806bb132aed7e20d47a081b`. Första add_worktree-anropet avvisades före Git (saknad branch_exists); korrigerat anrop skapade och verifierade rätt worktree innan kodändring. Äldre bootstrap-resurser adopteras inte.

**Källa:** A §§8–9, 25–27, 36; W §§29–33, 40. **Berör:** Git Manager, epicmerge, slutverifiering.

**Beroenden:** F-07. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera merge_epic_to_main med Coordinator-policy och komplett mergeunderlag. Kontrollera att alla tasks är integrerade och att review/tester avser aktuella epic- och maincommits. Persistéra merge-SHA; lämna epicstatus till service som kan verifiera resultatet.

**Konkreta kontrakt F-08:** Coordinator kör operatörskonfigurerad faktisk aggregate-/slutverifiering som argv. Scope binds till en explicit task-ID-lista från betrodd Coordinator-konfiguration; samtliga måste vara Done med registrerad F-07-merge, exakta parents och faktisk ancestry i epicen. Manuell review registreras som Operation för aktuella epic/main-SHA, testexitkod och taskmanifest; ändrad main kräver separat synk och ny verifiering. Pending-intent och operationstagg/parents ger idempotent recovery. Main-merge registrerar SHA och lämnar Epic MERGING; separat faktisk slutverifiering sparas även vid fel och sätter inte automatiskt Done. Ingen automatisk review eller scheduling. Schema 2 återanvänds.

**Resultat och kontrakt:** En manuellt utfärdad och registrerad Coordinator-review används under bootstrap; fas 10 producerar den automatiskt. Ändrad main kräver synkronisering och ny relevant verifiering. Konflikter eskaleras. Misslyckad slutverifiering efter merge lämnar spårbart ej-Done-läge och blockerar nästa epic.

**Acceptans**

- [x] **F-08.A1:** Aktuellt godkännande och taskunderlag ger --no-ff-merge till main med registrerat SHA.
- [x] **F-08.A2:** Integration/Worker, ofärdig task eller ändrad main avvisas utan merge.
- [x] **F-08.A3:** Avbrott efter merge kan avstämmas via operation och Git; det skapas ingen dubbel merge eller falsk Done.

**Verifiering:** Temporärt repository med aktuellt/föråldrat main, otillåtna roller och felinjicerad verifiering.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Worker-leverans F-08 (2026-10-08):** READY_FOR_REVIEW för task/e02-f08. EpicIntegrationService levererar verklig aggregate-/main-verifiering, manuell review, main→epic-synk och Coordinator-only --no-ff-merge. Explicit scope och taskens registrerade review/test/merge/parents/ancestry kontrolleras; Pending-intent och operationstagg möjliggör recovery utan dubbel merge. Sluttestfel sparar SHA och lämnar MERGING, inte Done. `uv run --locked pytest`: 163 passerade, 22 nya epicintegrationsprov; Ruff, diffkontroll och wheel/sdist-build passerar, exit 0. Git/SQLite/subprocesser är verkliga, runtime-handoff är fixtures. Tidigare F-07-Kanbanrad korrigerad till redan verifierad Done 3/3. Taskens egen review, merge och integrationstest återstår.

**Slutleverans F-08 (2026-10-08):** Bootstrap Integration godkänner `33eda4a976e85610f8b941c13b9fddffd20b2022` mot `1e4d9b329bb04a6a0806bb132aed7e20d47a081b`. Komplett diff 50932 bytes, SHA256 `ab387921585d2ad2d7d6d84ffc952d45d70c52026f312c39d8846681d3f98479`. Faktisk Task → Epic --no-ff-merge `1d6e2bea6fe9ff64cc0159eafe751c365becbf2f`; 163 pytesttester, Ruff, diffkontroll och wheel/sdist-build passerar på merge, exit 0. F-08.A1–A3 uppfyllda; TeamPlayer Done version 7 återläst. E-02 Active med 3/3 egen acceptans på epic-branchen, men F-09 och slutlig PR/main-integration/verifiering återstår. Se [review](docs/reviews/F-08.md).

### Task F-09 Avsluta Git resurser efter verifierad leverans

**Epic/fas/prioritet:** E-02 / 2 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `96091ef5-be75-4d81-af5f-ffceda85b50c`.

**Körbar:** Levererad — granskad/integrerad i E-02; TeamPlayer Done version 7 återläst.

**Arbetsstart F-09 (2026-10-08):** TeamPlayer InProgress återläst, konto och beroenden verifierade. Worker i `task/e02-f09`, `.worktrees/task-e02-f09`, bas `6aebea8777acc3227b699318da44ee4b831e6e7e`. Äldre bootstrap-resurser adopteras inte och utvecklingsworktrees städas inte av produktproven.

**Källa:** A §§8, 10, 36; W §§25–26, 38, 40. **Berör:** Git-adapter, resurspolicy, dokumentation.

**Beroenden:** F-07, F-08. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera försiktig remove_worktree och eventuell branchradering enligt dokumenterad retention. Kontrollera integrerat arbete, arbetsläge, ägarskap och att ingen aktiv körning använder resursen. Behåll run-, review- och mergehistorik.

**Konkreta kontrakt F-09 / retention:** Integration får explicit remove_task_worktree efter Done och faktisk registrerad taskmerge/review/test med aktuella Gitparents/ancestry. Repo-lås och SQLite skyddar kontroll/intention; Pending-operation före Git ger återförsök efter remove. Endast ägd taskpath under konfigurerad rot tas bort med Git worktree remove utan force. Dirty, ignored/ospårade filer, osäker index, pågående Git, ändrad branch/HEAD/ägare, annan resursägare eller Worker-slot blockerar. Registrerad runtime kräver bekräftad inaktivitet från betrodd adapter; frånvarande/okänd probe ger avstämningsbehov. Saknad resurs godtas bara med tidigare cleanup-intent/resultat. Branches och all run/review/mergehistorik behålls; branchradering och epiccleanup automatiseras inte. Schema 2 återanvänds.

**Resultat och kontrakt:** Cleanup är explicit och återförsökbar. Ointegrerat eller smutsigt arbete och resurser som används av annan run får inte tas bort. Saknad redan städad resurs ger ett känt resultat. Sessionsstopp och slotrelease kopplas in i Worker-livscykeln senare.

**Acceptans**

- [x] **F-09.A1:** Verifierat integrerad och oanvänd taskresurs tas bort utan att historik eller main ändras.
- [x] **F-09.A2:** Ointegrerat arbete, smutsigt worktree eller aktiv resurs skyddas från borttagning.
- [x] **F-09.A3:** Upprepad cleanup lyckas utan nya sidoeffekter; retentionbeslutet finns i driftinstruktionen.

**Verifiering:** Temporära worktrees med integrerade, ointegrerade och ocommittade ändringar samt upprepat cleanupanrop.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Worker-leverans F-09 (2026-10-08):** READY_FOR_REVIEW för task/e02-f09. TaskCleanupService kontrollerar registrerad faktisk leverans, F-05-ägarskap, exklusiv path/branch, inaktivitet och rent/olåst arbetsläge inklusive ignored-filer. Pending-intent före Git-remove utan force ger recovery med branch/historik bevarade; saknad okänd eller återuppstånden resurs raderas inte. Leveransbevis återanvänds av F-08 utan semantikändring. 24 cleanup-prov samt 22 epicintegrationsprov passerar (46 unika relevanta kontroller), Ruff/diffkontroll/wheel/sdist-build passerar, exit 0. Git/SQLite/subprocesser är verkliga; runtime-handoff/probe är fixtures, inget verkligt Herdr-stopp påstås. Hela suites integrationsgrind körs efter merge.

**Slutleverans F-09 (2026-10-08):** Bootstrap Integration godkänner `f9869a2b012ad11fcaef1543f02fd7e6d5f518b3` mot `6aebea8777acc3227b699318da44ee4b831e6e7e`. Komplett diff 38254 bytes, SHA256 `222c4bf956135205fbd77cf5f86d6468c3922c10ec7b1087300cc1f1e4abd708`. Faktisk Task → Epic --no-ff-merge `65097a826f5724f8be6750449e43a7381edcf72a`; 187 pytesttester, Ruff, diffkontroll och wheel/sdist-build passerar på merge, exit 0. F-09.A1–A3 uppfyllda; TeamPlayer Done version 7 återläst. E-02 Active med alla fem tasks Done och 3/3 egen acceptans; samlad slutreview, PR/main-merge och slutverifiering återstår. Se [review](docs/reviews/F-09.md).

## Epic E-03 Starta och återanslut agentruntime genom Herdr

**Fas:** 3. **Prioritet:** P1. **Kanban-status:** Done. **TeamPlayer Epic-ID:** `3b52b7d6-7527-4d44-a873-238f26067246`.

**Körbar:** Levererad — PR #3, main-merge och slutverifiering genomförda. **Beroende:** E-02 Done på main.

**Källa:** A §§7, 19, 31, 37; W §§6, 8, 10, 17, 38.

### Resultat och omfattning

Operatören kan skapa workspace och starta Codex i rätt worktree, skicka ett uppdrag, läsa status och återansluta eller stoppa den registrerade sessionen.

**Ingår:** Gränssnittsverifiering, Herdr/Codex-adaptrar, runtime-ID och ett verkligt integrationsprov. **Utanför:** Implementationsuppdrag, task-review och Kanban-automation.

**Gemensamma regler:** tillämpa samtliga sex kontrakt ovan och de ingående taskernas förvillkor. **Risk och beslutspunkt:** Tillgängliga API:er och resume/park-förmåga måste provas. F-10 dokumenterar vad runtime faktiskt stöder innan beroende kod byggs.

### Tasks och beroenden

| Task | Leverans | Taskberoenden utöver epicens beroende | Prioritet |
| --- | --- | --- | --- |
| F-10 | Verifiera Herdr och Codex gränssnitt | E-02 | P1 |
| F-11 | Skapa workspace och starta Codex i rätt worktree | F-10 | P1 |
| F-12 | Skicka uppdrag och observera start och status | F-11 | P1 |
| F-13 | Återanslut och stoppa registrerad runtime | F-12 | P1 |

### Epicacceptans

- [x] **E-03.A1:** Ett verkligt worktree kan kopplas till Herdr och Codex med beständiga workspace/pane/agent/session-ID.
- [x] **E-03.A2:** Uppdrag och status kan utväxlas utan manuell terminalinteraktion.
- [x] **E-03.A3:** Återanslutning och stopp berör rätt session; misslyckad start skapar inte en dold extra agent.

Epicen följer dessutom den gemensamma definitionen av Done. Acceptansen verifieras genom taskernas underlag och ett samlat prov av epicens resultat.

**Samlad verifiering E-03 (2026-10-08):** F-10–F-13 Done efter granskad Task→Epic-merge och tester. Egen acceptans 3/3: F-13:s faktiska F-05→F-11→F-12→F-13-serviceprov binder samma Git-worktree till beständiga runtime/session-ID, transport/native ACK/event utan manuell input och verifierat stopp/park/resume av samma session. F-11:s fel-/partial-/samtidighetsprov hindrar dolda dubbelstarter. På aktuell samlad merge `1a16aea9`: 262 tester/Ruff/build/diff/CLI passerar. [Samlat verkligt underlag](docs/runtime/F-13-prover.json). Alla testservrar stoppade. Coordinator slutreview och PR/main/slutverifiering genomförda enligt slutleveransen nedan.

**Slutleverans E-03 (2026-10-08):** Egen acceptans 3/3 och alla fyra tasks Done. Coordinator APPROVED `9a40965ce99c21df27ab4676e7489b05ec1a5899` mot main `1108b0f2dd8d587ecdb6deb702210cb14e02d2a2`; full diff 230965 bytes/SHA256 `f5436e4b05162a005350b7074c73704e0096f616f28bdb6c681c28b1694c2e1d`. [PR #3](https://github.com/johanLstang/HerdrCoordinator/pull/3), faktisk main-merge `0395728141b35f1e8fa3d7696c2467c634b3f56b`, exakta parents och identisk granskad tree verifierade. På faktisk main passerar 262 pytesttester (262.14 s), Ruff, wheel/sdist-build, diff och CLI --check exit 0. TeamPlayer Done återläst; beskrivning synkas med färsk version. [Slutreview](docs/reviews/E-03.md). Nästa E-04/F-14 från uppdaterad main.

### Task F-10 Verifiera Herdr och Codex gränssnitt

**Epic/fas/prioritet:** E-03 / 3 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `fd25939b-3ae9-4215-8edc-dd3415a696b5`.

**Körbar:** Ja — användaren har godkänt trust för exakt testrepo; fortsätt samma registrerade pane.

**Arbetsstart F-10 (2026-10-08):** HerdrCoordinator Write och blitterbot@gmail.com återverifierade; alla beroenden Done och E-02 PR #2/main 9beaf34 slutverifierad (187 tester). E-03 InProgress/Active och F-10 InProgress återlästa. Worker i `task/e03-f10`, `.worktrees/task-e03-f10`, från aktuell main/epicbas `1108b0f2dd8d587ecdb6deb702210cb14e02d2a2`. Utvecklingsbootstrap använder verifierad GitAdapter enligt AGENTS.md; inga produkt-/runtimefakta fabriceras.

**Källa:** A §§7, 31, 37; W §§6, 10–12, 17, 38. **Berör:** Adapterkontrakt, miljöprov, dokumentation.

**Beroenden:** E-02. **Externa förutsättningar:** X-01: Herdr och Codex ska vara installerade och åtkomliga i testmiljön med ett ofarligt testrepository.

**Arbetsinstruktion för Codex:** Inventera installerade Herdr/Codex-versioner och tillgängliga gränssnitt. Prova workspace, pane, start, prompt, status, återanslutning, stopp och möjlig parkering i testmiljö. Skriv ett adapterkontrakt med verifierade kommandon/anrop och kända begränsningar.

**Resultat och kontrakt:** Arkitekturens logiska operationsnamn översätts till verkliga anrop här. Dokumentera transport, signal för startbekräftelse, sessions-ID och kapabiliteter för roll/sandbox. Spara provresultat utan credentials; ej stödd funktion blir konkret blockerare.

**Acceptans**

- [x] **F-10.A1:** Varje erforderlig adapteroperation har verifierat anrop/resultat eller specificerad blockerare.
- [x] **F-10.A2:** En ny testsession kan identifieras och återanslutas med beständigt ID.
- [x] **F-10.A3:** Parkering, startbekräftelse och möjliga sandboxgränser redovisas separat från antaganden.

**Verifiering:** Manuellt avgränsat verkligt prov med inspelade sanerade resultat och versionsuppgifter.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Hinder F-10 (2026-10-08):** Herdr 0.9.3/Codex 0.161.0 provade i separat server `hc-f10-20261008`, workspace `w1`, pane `w1:p1`, agent `hc-f10-codex`. Start gav `agent_not_ready`; get/read bekräftar Codex “Trust this folder?” för `.herdr/probes/f10/repo`. Herdrs inbyggda skill kräver användarinput före dialogbeslut; beslut begärt, ingen input skickad. Promptprov avvisades korrekt `agent_blocked`, ingen dubbel start. Verkliga app-server sandboxprov passerar skriv-/nätkontroller men tillåter läsning utanför cwd. Nästa ansvariga roll: operatören beslutar om trust, därefter fortsätter samma agent med prompt/session/resume/stopp/park. F-11 blockeras av F-10; ingen ändrad arbetsordning. [Sanerat kontrakt och prov](docs/runtime/Herdr-Codex-kontrakt.md). Ingen acceptans markerad som komplett; E-03 förblir Active.

**Återupptagning F-10 (2026-10-08):** Användaren godkände uttryckligen trust för denna testrepo. TeamPlayer InProgress återupptaget med färsk version; trust-dialogen godkänd i samma pane via explicit agentnamn. Tidigare hinder ovan är historik; nästa steg är faktisk sessions- och livscykelverifiering.

**Verifiering F-10 (2026-10-08):** Trust-beslutet är löst av användaren. Verkliga Herdr/Codex-prov omfattar readiness, korrelationssvar, native sessions-ID, processstopp, samma-ID-resume och interrupted-turn. Isolerad `--no-daemon` väljs; alla fem registrerade processidentiteter försvann efter stopp. Private-session `01a11ab7-a01c-7e70-8203-e7a26abd3526` återupptogs med exakt tidigare markör. App-server read/resume bekräftar ID/cwd/historik/readOnly och completed/completed/interrupted. Sandboxprov verifierar skriv-/nätgränser men medger läsning utanför cwd. Testservern är bekräftat stoppad, produktservern orörd. [Kontrakt](docs/runtime/Herdr-Codex-kontrakt.md) och [sanerat JSON-underlag](docs/runtime/F-10-prover.json). Acceptans 3/3 verifierad; Integration-review, faktisk merge och dokumentkontroller passerar.

**Leverans F-10:** Bootstrap Integration APPROVED task `0f103bf0bbcfcbe1b74109d1ce7edb662c2da717` mot epic `1108b0f2dd8d587ecdb6deb702210cb14e02d2a2`; faktisk --no-ff-merge `7dfc54b3376e6699233e261688a6503b623243c0`, exakta parents/tree återlästa. Dokument-/länk-/JSON-provkonsistens och diffkontroll passerar på merge. TeamPlayer Done återläst. [Review](docs/reviews/F-10.md). E-03 Active, egen acceptans 0/3; fortsätt F-11.

### Task F-11 Skapa workspace och starta Codex i rätt worktree

**Epic/fas/prioritet:** E-03 / 3 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `784fbbcf-dcf5-475d-940f-bb4039cf40fe`.

**Körbar:** Ja — F-10 verifierad/integrerad, E-02 Done på main och X-01 verifierad i samma testrepo.

**Källa:** A §§7, 19, 37; W §§6, 10, 38. **Berör:** Herdr/Codex-adapter, TaskRun/EpicRun, operationer.

**Beroenden:** F-10. **Externa förutsättningar:** X-01 och verifierat kontrakt från F-10.

**Arbetsinstruktion för Codex:** Implementera verifierade workspace/pane- och sessionstarter med kontrollerad cwd och beständig koppling till run. Spara externa ID:n efter varje lyckat delsteg och återfinn dem vid upprepat anrop; skicka ännu inga produktuppdrag.

**Resultat och kontrakt:** Startoperationen kontrollerar worktreeägare och förväntad branch. Fel efter skapad workspace lämnar den registrerad för avstämning. En befintlig matchande session återanvänds; osäkert ägarskap blockerar start.

**Acceptans**

- [x] **F-11.A1:** En session startar i tilldelat worktree och alla tillgängliga runtime-ID:n sparas.
- [x] **F-11.A2:** Dubbel start ger samma ägda session utan extra agent.
- [x] **F-11.A3:** Fel cwd och fel efter workspace-skapande redovisas utan falsk startbekräftelse.

**Verifiering:** Adapterprov med fel efter varje delsteg samt verkligt startprov enligt F-10.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start/kontrakt F-11 (2026-10-08):** Task plockad med verifierad User-tilldelning och alla TeamPlayer-beroenden Done. `task/e03-f11` från aktuell epic `e7bdf34eb142838ab7a66a9a70769c747e354376`. Använd det [verifierade runtimekontraktet](docs/runtime/Herdr-Codex-kontrakt.md): explicit Herdr-session, codex --no-daemon, operatörsvald sandbox, branch/path/ägare före start. Beständig STARTING/slotreservation före sidoeffekter; inga produktuppdrag eller WORKING i denna task. Workspace- och agent-ID sparas efter kända svar. Efter okänd skapandeskrivning återförsök inte; efter okänt startutfall återläs endast känd pane/agent och bekräfta faktisk process/cwd/readiness. Saknat nytt Codex-ID före första turn förblir nullable och fylls av senare verifierad signal.

**Verifiering F-11:** 26 kontrollerade startprov passerar på aktuell kod; tidigare full regression 211 passerade före de sista branch-/cwdkontrollerna. Verkliga Herdr/Codex-start/repeat/reopen med F-05-registrerade Git/SQLite-test-runs använder samma agent, slot och workspace/tab/pane/terminal/process-ID. Ingen produktprompt skickad, Codex-ID nullable före första turn. Kodens CodexAdapter thread/read verifierad separat mot bevarad F-10-session. Readiness bekräftas via actual /proc argv/cwd/startTime; kända partialfel och CLI-stderr hanteras. Ruff, diffkontroll och wheel/sdist-build passerar. [Start-/recoverykontrakt](docs/runtime/F-11-start.md), [sanerade prov](docs/runtime/F-11-prover.json). F-11 acceptans 3/3. Integration APPROVED `dacc4738a2a8ad487b3a87da998b99fefa7b9eb6` mot `e7bdf34eb142838ab7a66a9a70769c747e354376`; faktisk no-ff-merge `4c9956ac7e64de0f87f6f2b8230a344164ed753f`, exakta parents/tree återlästa. På merge passerar 213 pytesttester, Ruff, build, diff och CLI --check, exit 0. TeamPlayer Done version 7 återläst. [Review](docs/reviews/F-11.md). E-03 Active; fortsätt F-12.

### Task F-12 Skicka uppdrag och observera start och status

**Epic/fas/prioritet:** E-03 / 3 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `8f1c732d-8ada-4e39-b2f1-b140f2795517`.

**Körbar:** Ja — F-11 integrerad/verifierad på epicen och E-02 Done på main; X-01/statuskontrakt verifierade.

**Källa:** A §§7, 19–20, 37; W §§10–11, 15, 19. **Berör:** Prompttransport, statusadapter, events.

**Beroenden:** F-11. **Externa förutsättningar:** X-01 och statusmekanism verifierad i F-10.

**Arbetsinstruktion för Codex:** Implementera sändning av strukturerat uppdrag, detektion av Worker-bekräftelse och statusobservation. Knyt inkommande meddelanden till registrerad session/run. Definiera säkert beteende vid utebliven, upprepad eller för gammal signal.

**Resultat och kontrakt:** Prompt levereras till rätt pane/session med korrelations-ID. Levererad text betyder inte att arbete startat. Transporthändelse och domänövergång hålls separata; okänd avsändare eller otolkbar status leder inte till WORKING eller READY_FOR_REVIEW.

**Acceptans**

- [x] **F-12.A1:** En skickad prompt når rätt session och matchande startbekräftelse blir ett verifierbart event.
- [x] **F-12.A2:** Utebliven bekräftelse ger timeout/fel och lämnar tasken före WORKING.
- [x] **F-12.A3:** Dubbel eller främmande status accepteras inte som nytt giltigt resultat.

**Verifiering:** Kontrollerad transport med duplicerade/försenade signaler samt verkligt prompt/statusprov.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start/kontrakt F-12 (2026-10-08):** Integration plockade tasken med verifierad User-tilldelning och Done-beroenden; Worker i `task/e03-f12` från epic `2b23924fc6cbab3ccc65c79a66f6a0c54c962393`. Beständig unik dispatchoperation per run, nonce/korrelations-ID och prompt-hash före sändning. Matchande WORKING-ACK måste vara ett faktiskt Codex-agentmeddelande från registrerad session och ny turn/item efter sparad baslinje, med exakt project/epic/run/task/korrelation. Generisk Herdr-status eller promptens egen text räcker inte. Okänt transportutfall observeras utan blind omsändning; timeout håller STARTING/slot. Dubletter registrerar inget nytt event. API är internt; implementation/taskreview/TeamPlayer-automation tillhör senare epics.

**Verifiering F-12:** 27 aktuella uppdragsprov passerar (24.59 s); tidigare kombinerat prov 51 start-/transportfall passerade. Ruff, build och diffkontroll exit 0. Verklig F-05/F-11-start, prompt/hash/ACK från Codex-session `01a11af6-8719-7763-a6d8-2a50050b8574`, turn/item/event och upprepning/SQLite-reopen verifierade utan ny prompt. Explicit testserver stoppad efter agent frånvarande/shell-only/processidentiteter borta; historik och slotclaim bevarade. [Uppdragskontrakt](docs/runtime/F-12-uppdrag.md), [sanerade prov](docs/runtime/F-12-prover.json). Acceptans 3/3. Integration APPROVED `cc10306209133a06d99416fbd971167364c8ae68` mot `2b23924fc6cbab3ccc65c79a66f6a0c54c962393`; faktisk --no-ff-merge `06d64898f3a47856ca4f403ab469a6f261fcc1e6`, exakta parents/tree verifierade. På merge passerar 240 tester (234.72 s), Ruff/build/diff/CLI, exit 0. TeamPlayer Done version 7 återläst. [Review](docs/reviews/F-12.md). Fortsätt F-13; E-03 Active.

### Task F-13 Återanslut och stoppa registrerad runtime

**Epic/fas/prioritet:** E-03 / 3 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `83a64bd8-6bfd-4988-82dd-40f3aca590a5`.

**Körbar:** Ja — F-12 verifierad/integrerad på epicen, E-02 Done på main och X-01 verifierad.

**Källa:** A §§7, 28, 37; W §§8, 17–18, 26, 38. **Berör:** Herdr/Codex-adapter, runtime-livscykel.

**Beroenden:** F-12. **Externa förutsättningar:** X-01; park/resume måste vara styrkt innan F-31 och F-32 kan verifieras live.

**Arbetsinstruktion för Codex:** Implementera återanslutning till registrerad Codex-session och idempotent stopp av ägd agent. Förbered verifierad park/resume-kapabilitet för fas 8. Dokumentera start, stop, timeout och skillnaden mellan tappad anslutning och förlorad session.

**Resultat och kontrakt:** Återanslutning skapar inte ny task, branch eller worktree. Saknad session rapporteras och kan bara återupptas via runtime som verifierats stödja det. Stoppa inte en annan run; okänt stoppresultat måste avstämmas innan resursen betraktas som fri.

**Acceptans**

- [x] **F-13.A1:** Återanslutning använder samma session-ID och korrekt worktree.
- [x] **F-13.A2:** Upprepat stopp av redan stoppad ägd session är säkert och påverkar inte en annan agent.
- [x] **F-13.A3:** Saknad session och obekräftat stopp ger tydliga resultat som kan eskaleras.

**Verifiering:** Adapterprov samt verkligt start–återanslut–stopp med dokumenterade runtimebegränsningar.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start/kontrakt F-13 (2026-10-08):** Task plockad med verifierad User-tilldelning och Done-beroenden; Worker i `task/e03-f13` från epic `d84792256fa2ee656fcdd7b78e6a4331327467f4`. Återanslut levande ägd runtime med observation, utan ny start. Stopp journalför intent och Linux PID/startTime, barn och foreground-processgrupper före signaler; registrerat namn, pane och process måste matcha. Ingen input till blocked/unknown-dialog. Aktiv turn avbryts före TUI-exit; agent frånvarande, shell-only och samtliga fångade identiteter/grupper inaktiva krävs före slotrelease. Aktiv task stoppas till PARKED via konkret BLOCKED-orsak; resumefas/session/worktree bevaras. Explicit resume från bekräftat stopp reserverar slot före exakt Codex resume UUID, ingen ny konversation. Okänt start/stopp/resultat observeras utan ersättningsresurser; nya generationer har eget operations-ID. Full Attention-policy/scheduling och svarstransport tillhör senare features.

**Verifiering F-13:** 22 aktuella lifecycleprov passerar (20.69 s); F-11:s 26 startprov och F-12:s 27 uppdragsprov passerade med adapterändringen. Ruff/build/diff exit 0. Verklig F-05→F-11→F-12→F-13-livscykel styrks för Codex-session `01a11b07-3768-7651-b2c2-46e2ff817af8`: same-session reconnect/reopen, två verifierade stopp/park/slotrelease och resume till samma branch/worktree/fas utan ny konversation. Varje stopp fångade fem processidentiteter och tre grupper; namngiven testserver stoppad. Barn som lever kvar håller slotclaim i kontrollerat prov. [Livscykelkontrakt](docs/runtime/F-13-livscykel.md), [sanerade prov](docs/runtime/F-13-prover.json). Acceptans 3/3. Integration APPROVED `fc3f8e51a74ed64dc35b8f036533ef7bf8a9ed4a` mot `d84792256fa2ee656fcdd7b78e6a4331327467f4`; faktisk no-ff-merge `1a16aea96e310d8267f1cf50333057e5e9f0d201`, exakta parents/tree återlästa. På merge passerar 262 tester (257.66 s), Ruff/build/diff/CLI exit 0. TeamPlayer Done version 7 återläst. [Review](docs/reviews/F-13.md). E-03 Active; fortsätt samlad epicreview och PR/main-integration.

## Epic E-04 Låt en Worker leverera en verifierbar task

**Fas:** 4. **Prioritet:** P1. **Kanban-status:** Done. **TeamPlayer Epic-ID:** `242ffa18-da4e-4496-8e9f-c4c1b4d8315c`.

**Körbar:** Ja — E-03 Done på main; externa villkor anges per task. **Beroende:** E-03 Done på main.

**Källa:** A §§19–20, 31, 38; W §§10–12, 15, 19, 38–40.

### Resultat och omfattning

Operatören kan lämna en explicit task och få committad implementation samt verifierad READY_FOR_REVIEW från en ensam Worker.

**Ingår:** Taskinmatning, Worker-prompt, start, rapportkontrakt och ett verkligt taskprov. **Utanför:** Automatisk review, merge, TeamPlayer-koppling och två parallella Workers.

**Gemensamma regler:** tillämpa samtliga sex kontrakt ovan och de ingående taskernas förvillkor. **Risk och beslutspunkt:** En agentrapport kan vara felaktig. F-16 jämför rapporten med Git och F-17 provar faktiska runtime- och behörighetsgränser.

### Tasks och beroenden

| Task | Leverans | Taskberoenden utöver epicens beroende | Prioritet |
| --- | --- | --- | --- |
| F-14 | Beskriv ett Worker uppdrag och rapportkontrakt | E-03 | P1 |
| F-15 | Starta en explicit task med en Worker | F-14 | P0 |
| F-16 | Verifiera Worker rapport mot committat arbete | F-15 | P0 |
| F-17 | Verifiera en verklig Worker leverans | F-16 | P1 |

### Epicacceptans

- [x] **E-04.A1:** En manuellt angiven task leder till arbete i eget worktree och giltig committad överlämning.
- [x] **E-04.A2:** READY_FOR_REVIEW registreras först efter oberoende kontroller av commit, arbetsläge och testunderlag.
- [x] **E-04.A3:** Ingen automatisk merge utförs och tasken blir inte Done i Worker-MVP.

Epicen följer dessutom den gemensamma definitionen av Done. Acceptansen verifieras genom taskernas underlag och ett samlat prov av epicens resultat.

### Task F-14 Beskriv ett Worker uppdrag och rapportkontrakt

**Epic/fas/prioritet:** E-04 / 4 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `10bfff5f-ba3a-4f10-8510-f8578da7a747`.

**Körbar:** Ja — E-03 PR #3/main 0395728 slutverifierad; inga ytterligare externa villkor.

**Källa:** A §§20, 31, 38; W §§11–12, 19. **Berör:** Taskspecifikation, Pydantic-schema, Worker-prompt.

**Beroenden:** E-03. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera validerad lokal taskinmatning och versionerat uppdrags/rapportformat. Skapa Worker-prompt med mål, krav, acceptans, källor, task/epic-ID, branch, worktree och bascommit. Dokumentera D-04 och hur äldre textvarianter normaliseras.

**Resultat och kontrakt:** Task hör till exakt en epic. Rapport innehåller status, task/run-ID, branch, commit, sammanfattning, tester, ändrade filer och begränsningar. BLOCKED innehåller orsak och inputbehov. Metadata får inte tolkas som kommandon; prompten ger inte rollbehörighet.

**Acceptans**

- [x] **F-14.A1:** En komplett lokal task ger ett reproducerbart uppdrag med alla källor och avgränsningar.
- [x] **F-14.A2:** Saknad acceptans, ogiltig epic-koppling eller okänd rapportversion avvisas innan start.
- [x] **F-14.A3:** STATUS/TASK-varianter från källexemplen normaliseras bara om identiteten kan verifieras.

**Verifiering:** Schema- och promptprov med normalfall, saknade fält och rapporter från båda dokumentens exempel.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start/D-04 F-14 (2026-10-08):** Task plockad med verifierad User-tilldelning och Done-beroenden, `task/e04-f14` från aktuell main/epic `92be75b6812a8f2f1e8f11aa892322fd81e21b92`. Lokal taskspec och uppdrag använder schema/prompt version 1; slutrapporter version 1 med READY_FOR_REVIEW eller BLOCKED. E-03:s korrelerade WORKING-ACK är separat transportkontrakt. Rapportmetadata är påståenden: sessionproveniens kommer från betrodd adapter, Git/testbevis verifieras i F-16. Legacy STATUS/TASK/TASK_ID normaliseras endast med matchande registrerad session och run/epic/task/branch; kort commit kräver matchande full observerad taskcommit, annars avvisas. Okänd version/extra eller dubbla JSON-/textfält och fel identitet avvisas. Worker-policy versioneras under prompts och paketeras; data JSON-kodas och körs inte som kommandon.

**Worker READY_FOR_REVIEW F-14 (2026-10-08):** 35 schema-/prompt-/rapporttester passerar (0.54 s), Ruff, wheel/sdist-build och diffkontroll exit 0. Installerad/extraherad wheel innehåller och läser den identiska Worker-policyn utan checkout-fallback. D-04 dokumenteras med tre genererade scheman och validerat lokalt exempel i [kontraktet](docs/worker/F-14-kontrakt.md). Ingen runtime/state/Gitbevisverifiering införs. Integration review/merge och regression återstår; tasken förblir Active.

**Integration/verifierad leverans F-14 (2026-10-08):** APPROVED cef6a699e8358e205d57ae2751d3303cf9f8adb7 mot epic 92be75b6812a8f2f1e8f11aa892322fd81e21b92; komplett diff 57213 bytes/SHA256 dc6225be8db9a848ffbc64a010c49800def2ae8f6ef98aa65f1a5f06e98917b6. Faktisk --no-ff Task → Epic 258010c5b655d103df3f385ce17984983c892b9b, exakta parents och identisk granskad tree verifierade. 297 pytesttester passerar (263.25 s), Ruff/build/diff/CLI --check exit 0. Kriterier A1–A3 verifierade genom 35 kontraktprov. TeamPlayer Done återläst; [review](docs/reviews/F-14.md). E-04 Active med egen acceptans 0/3 till samlad Worker-leverans. Nästa F-15.

### Task F-15 Starta en explicit task med en Worker

**Epic/fas/prioritet:** E-04 / 4 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `1d8feb08-94fe-42a1-a2ca-fefba83cc40d`.

**Körbar:** Ja — F-14 verifierad och mergad till aktuell epic; E-03 Done på main.

**Källa:** A §§19, 29–30, 38; W §§10, 15, 40. **Berör:** Taskservice, MCP, Git/Herdr, persistens.

**Beroenden:** F-14. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera task_start för explicit task med en slot i denna fas. Validera roll och task, claima atomiskt, skapa resurser, starta session och leverera prompt. Registrera varje delsteg och sätt WORKING först efter bekräftelse.

**Resultat och kontrakt:** Flöde PLANNED → CLAIMED → STARTING → WORKING. CLAIMED/STARTING reserverar slot enligt D-03. Redan påbörjad task returnerar befintlig run. Delvis skapade resurser avstäms vid retry; en annan task eller session får inte tillägnas.

**Acceptans**

- [x] **F-15.A1:** Giltig task får en enda run, korrekt bas, eget worktree och bekräftad Worker.
- [x] **F-15.A2:** Samtidiga eller upprepade starter av samma task skapar inte fler resurser.
- [x] **F-15.A3:** Startfel lämnar sparade delsteg och tasken ej WORKING; ingen extra slot kan bokas för att kringgå gränsen.

**Verifiering:** Integrationsprov i temporärt Git med kontrollerad Herdr-adapter, dubbla starter och fel efter varje sidoeffekt.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start/kontrakt F-15 (2026-10-08):** Verifierad User-tilldelning och alla beroenden Done, task/e04-f15 från epic b7c058f. Lokal version-1-spec valideras före mutation; task-run, immutable spec/prompt och slot 1 sparas atomiskt före Git/Herdr. Phase 4 har en Worker även om grundkonfiguration tillåter två. F-05 får separat intentförberedelse utan Git-mutation; F-11/F-12 används för resurser och native ACK. Upprepning observerar samma run/journal och okända externa resultat skickas inte blint igen. MCP task_start aktiveras endast med betrodd operatörskonfiguration av explicit Herdr-session, använder inline spec och anslutningens registrerade Integration-identitet. Inga statusbevis från Worker-argument. Externa förutsättningar kräver betrodd preflight; lokala beroenden kräver faktisk Done-leverans. Full Worker-isolering/verklig leverans verifieras i F-17; ingen automatisk merge införs.

**Worker READY_FOR_REVIEW F-15 (2026-10-08):** 29 taskstartprov och F-11/F-12:s 53 prov passerar (82 total, 57.12 s); F-05/MCP:s befintliga 35 prov passerar i tidigare riktad körning. Tre CLI-prov verifierar explicit session/Integration-konfiguration, saknad faktisk Herdr-miljö och inget implicit runtime-start. Ruff/build/diff passerar. [Start- och recoverykontrakt](docs/worker/F-15-start.md). Verkligt Git/SQLite med kontrollerad runtime; faktisk Worker-leverans/full policy F-17. Integration review/merge/regression återstår.

**Integration/verifierad leverans F-15 (2026-10-08):** APPROVED `f150f5cfa370faefe70b3bd906e57d3cb8564ffd` mot `b7c058f391dbc681d647c791b5cbaf64d51f74c0`; full diff 54007 bytes/SHA256 `a30ea944044933f55fe0e90579aeed4bbbcda206c46ea44e0262b22fe38bae91`. Faktisk Task → Epic --no-ff `a61f181d9890bd58f01baa83413b8d6e6b613a1b`, exakta parents och identisk granskad tree. 329 tester på faktisk merge (284.66 s), Ruff/build/diff/CLI exit 0. TeamPlayer Done återläst. [Review](docs/reviews/F-15.md). E-04 Active, egen acceptans 0/3; faktisk Worker/policy återstår i F-17. Nästa F-16.

### Task F-16 Verifiera Worker rapport mot committat arbete

**Epic/fas/prioritet:** E-04 / 4 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `472fbfc1-4e51-4eba-bfbe-490edb090546`.

**Körbar:** Ja — F-15 verifierad och mergad till aktuell epic; E-03 Done på main.

**Källa:** A §§20–22, 38; W §§19–20, 25. **Berör:** task_report_ready, Git-fakta, testunderlag.

**Beroenden:** F-15. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera rapportmottagning för egen task. Verifiera commitexistens, branchinnehåll, rent worktree och testunderlag; spara validerad överlämning. Ta emot blockerarrapport utan att bygga hela parkflödet i denna task.

**Resultat och kontrakt:** READY_FOR_REVIEW är möjligt efter WORKING och med matchande run/session. Testunderlag ska ange kommando, exitkod och commitkoppling; agentens PASS-sträng är inte ensam verifiering. Okänt eller otillräckligt underlag blockerar review. Full Attention/park kommer i E-08.

**Acceptans**

- [x] **F-16.A1:** En giltig commit och spårbart testunderlag ger READY_FOR_REVIEW med Kanban-mappning Active.
- [x] **F-16.A2:** Påhittad SHA, smutsigt worktree, främmande task eller misslyckat test avvisas.
- [x] **F-16.A3:** Duplicerad överlämning återanvänds; tasken mergeas inte och blir inte Done.

**Verifiering:** Git-fixtures och rapportprov med falska SHA, fel ägare, ocommittat arbete och kända testutfall.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start/kontrakt F-16 (2026-10-08):** Verifierad User och Done-beroenden, task/e04-f16 från bf36c58. Slutrapport hämtas av betrodd Codex-adapter från registrerad session/cwd och en avslutad native agentMessage efter F-12:s ACK; inga avsändar-/statusbevis från Workerargument. Integration kan collect; Worker-MCP task_report_ready/blocked anger bara eget tasktarget, inte godtycklig rapport eller testkommando. F-14 normaliserar innehåll, F-05/F-06 kontrollerar ägare/HEAD/rent worktree. Operatörskonfigurerat test-argv körs oberoende och binds till faktisk commit/epicbas före READY. FAILED/PENDING testbevis ger ingen READY och upprepas inte blint; en betrodd Integration kan begära explicit nytt verifieringsförsök. Native blockerarrapport sparar reason/input, BLOCKED/Attention behåller slot/session; full park/release återstår. Handoff/operation/event/proveniens sparas idempotent utan merge/Done.

**Worker READY_FOR_REVIEW F-16 (2026-10-08):** 32 rapport-/Git-/MCP-/proveniens-/recoveryprov och 22 F-07-integrationsprov passerar (54 total, 73.65 s). Riktad CLI/MCP/startup-körning passerade (64 total, 48.57 s) före de två sista ACK-/unknown-test-proven. Ruff/build/diff exit 0. [Rapportkontrakt](docs/worker/F-16-rapporter.md). Operatörens bounded test-argv/timeout i TOML; subprocess får minimal miljö och hash binds till argv/miljö. Exempelkonfiguration använder en Worker under fas 4. Ingen merge/Done/slotrelease i produktservicen; full faktisk Worker och filesystem-/process-/testisolering F-17. Integration review/merge/regression återstår.

**Integration/verifierad leverans F-16 (2026-10-08):** APPROVED `e6ec1fec2de7beef458d22c16c79d6d84d655c1a` mot `bf36c581bb8f87bf292c77787d7cd1564c42451a`; full diff 54591 bytes/SHA256 `389606c8c7df0cb5bc235306889095abe1f3caf1c93b7ab5809393a28253da5b`. Faktisk Task → Epic --no-ff `575c8efa9d536039860d593be28dc1ace93dd3b5`, exakta parents och identisk granskad tree. 361 tester på faktisk merge (319.11 s), Ruff/build/diff/CLI exit 0. TeamPlayer Done återläst. [Review](docs/reviews/F-16.md). E-04 Active, egen acceptans 0/3; verklig Worker och behörighetsprov F-17 återstår.

### Task F-17 Verifiera en verklig Worker leverans

**Epic/fas/prioritet:** E-04 / 4 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `9ae60f57-9194-4bf8-8763-d56cddfdc868`.

**Körbar:** Ja — F-16 verifierad/mergad, E-03 Done på main och X-01 tidigare verifierad; aktuella runtimevillkor återkontrolleras före prov.

**Källa:** A §§31, 38, 50; W §§11–12, 19, 40. **Berör:** Worker-policy, runtimekonfiguration, manuellt integrationsprov.

**Beroenden:** F-16. **Externa förutsättningar:** X-01 och möjligheten att köra ofarliga runtimebehörighetsprov.

**Arbetsinstruktion för Codex:** Kör en liten ofarlig implementationstask genom hela Worker-MVP i testrepository. Aktivera och dokumentera verifierade runtimebegränsningar från D-02/F-10. Samla Git-, run- och testunderlag och beskriv exakt vilka gränser som tekniskt kan upprätthållas.

**Resultat och kontrakt:** Ett eget worktree och promptregler ersätter inte OS/sandboxkontroll. Orchestratorns kritiska verktyg ska neka Worker start av annan task och merge. Om runtime kan kringgå nödvändiga gränser via shell registreras blockerare inför autonom drift i E-10; gränsen får inte redovisas som tekniskt säkrad.

**Acceptans**

- [x] **F-17.A1:** En verklig Worker producerar ändrad kod, commit och verifierad överlämning i rätt task-worktree.
- [x] **F-17.A2:** Main och epic är oförändrade; ingen automatisk merge sker.
- [x] **F-17.A3:** Otillåtna orchestratoranrop avvisas och faktisk filesystem/kommandobehörighet redovisas med provresultat.

**Verifiering:** Verkligt taskprov med före/efter-SHA, sandbox/policykontroll och kontroll av andra worktrees.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start/kontrakt F-17 (2026-10-08):** Task/e04-f17 från epic a73db1d med verifierad User och Done-beroenden. Verklig liten Python/unittest-Worker i redan godkänt F-10-testrepo, explicit server hc-f17-20261008 och F-05→F-15→F-16. Promptleveransen får inte vänta på hela implementationen före ACK-observation: Herdr använder --wait --until working --timeout enligt verifierad CLI-grammatik; anropet väntar på arbetsstart, F-12 observerar korrelerad native ACK separat före deadline. Faktiska Git-/filesystem-/kommandobegränsningar redovisas med ofarliga prover; olösta gränser registreras konkret inför E-10-autonomi enligt featurens kontrakt, inte som säkrad isolering. Ingen testmain-/epicmerge. Startbanner avfärdas manuellt i provets operatörspreflight; det ändrar inga säkerhetsinställningar. Misslyckade prov bevaras och F-13 stoppar/verifierar inaktivitet före slotrelease. Ingen blind omleverans efter timeout. Installerad Codex thread/read i separat metadata-child rekonstruerar pågående native turn som interrupted; ACK får godtas där endast med samtidigt verifierad fysisk working-runtime och oförändrad session/process samt exakt ny userprompt och korrelerad agentACK. Det är startbevis, aldrig slutrapport/Done. Avslutad rapport kräver fortsatt completed-turn och idle runtime.

**Worker-underlag F-17 (2026-10-08):** Verklig native Worker-run `25bf44fa-2aff-45d0-b57d-e732fc722dce`, ACK under working före deadline och commit `5e23126269027af55e9fcb0d5a528238129792eb`. Sex riktiga unittest + oberoende F-16-verifiering gav READY_FOR_REVIEW; duplicate EXISTING utan ändring. Fixture main 7ce621a och epic 5027484 oförändrade, samtliga provworktrees rena, ingen merge/Done. F-13 bekräftade stopp/inaktivitet/slotrelease. [Verkligt prov och gränser](docs/worker/F-17-verklig-worker.md), [native underlag](docs/worker/F-17-prover.json). Bevarade misslyckade försök; inga återställda deadlines/retroaktiva ACK. Verifierad MCP-Worker nekas start/merge/främmande scope. Outside-read tillåts; faktisk Git-eskaleringsbegäran accepterades; F-16-testsubprocess kan skriva utanför worktree. Dessa gränser är inte säkrade. **Hinder före F-38/E-10-autonomi:** skyddad DB/config/credentials, kontrollerad Git/approval, isolerade tester och input-readiness måste verifieras i målmiljön av Coordinator/operatör och Integration. F-17 review/integration återstår.

**Worker READY_FOR_REVIEW F-17 (2026-10-08):** 74 riktade ACK/rapport/MCP-prov passerar (77.39 s); tidigare ACK/taskstart 59 prov (62.10 s). Ruff, wheel/sdist-build, diff och faktiskt testserverstopp exit 0. Fyra nya ACK-projektionstester verifierar working, idle/done och främmande ACK; timeoutregressionen kvarstår. Verklig Worker, oberoende sex-test-handoff och negativa kapabilitetsprov enligt underlaget ovan. Hinder inför F-38 registrerat i både backlogg och TeamPlayer utan att starta den tasken. Integration review/merge/regression återstår.

**Integration/verifierad leverans F-17 (2026-10-08):** APPROVED `7e0f8bbb13db8c74531dc0d7d5c64fa621bbf280` mot `a73db1d9c886fd8fdf4a920827179f704edae349`; komplett diff 56594 bytes/SHA256 `e55305faa71472f2140c2dcd4e389213cebb6c6ac217ec7846233db1cf921392`. Faktisk --no-ff Task → Epic `fe3eb71f34103da4e0a20ff55e24d3a34aca2f79`, exakta parents/tree. 365 tester (312.03 s), Ruff/build/diff/CLI exit 0 på faktisk merge. TeamPlayer Done återläst. [Review](docs/reviews/F-17.md). E-04 Active, egen acceptans 3/3 från samlad verklig Worker-MVP; PR/main/slutverifiering återstår. Föregående review/väntan ovan är nu avslutad historik.

**Coordinator/verifierad slutleverans E-04 (2026-10-08):** APPROVED `e570eb7fef4e8026d8be6000b5bddc113af1355e` mot `92be75b6812a8f2f1e8f11aa892322fd81e21b92`; full diff 230015 bytes/SHA256 `170c61b2c0e2b65f7e86e4a2dd5f2ee017ac9dc0150ac6b570b85bba64ba6b5c`. [PR #4](https://github.com/johanLstang/HerdrCoordinator/pull/4), faktisk mainmerge `56c5aff928e4d093c2507c39afcc28b96e3229ba`, exakta parents/tree. `uv run --locked pytest`:365 passed (311.53s) på faktisk main, Ruff/build/diff/CLI exit0. E-04 Done återläst i TeamPlayer, egen acceptans3/3. [Slutreview](docs/reviews/E-04.md). Tidigare PR/main-väntan är avslutad historik; F38 runtimegate kvarstår. Nästa E-05/F-18 från verifierad main.

## Epic E-05 Granska korrigera och integrera en task

**Fas:** 5. **Prioritet:** P1. **Kanban-status:** Done. **TeamPlayer Epic-ID:** `9d4ff24d-71a6-4e02-9498-bbbaee7e1db8`.

**Körbar:** Ja — E-04 verifierad/Done på main; externa villkor anges per task. **Beroende:** E-04 Done på main.

**Källa:** A §§20–22, 31, 39; W §§20–25, 38–40.

### Resultat och omfattning

En task kan gå från Worker-överlämning genom granskning och korrigering till verifierad integration i epic-branchen.

**Ingår:** Reviewkontext, Integration-policy för review, feedback till samma Worker, versionsbunden approval och task-Done. **Utanför:** Långlivad Integration Agent som själv schemalägger hela epicen samt Coordinator-slutreview.

**Gemensamma regler:** tillämpa samtliga sex kontrakt ovan och de ingående taskernas förvillkor. **Risk och beslutspunkt:** Review kan bli inaktuell under parallellt arbete. F-18 och F-20 binder underlag och beslut till exakta commits. En granskande Integration-session används innan E-09 etablerar dess hela livscykel.

### Tasks och beroenden

| Task | Leverans | Taskberoenden utöver epicens beroende | Prioritet |
| --- | --- | --- | --- |
| F-18 | Bygg komplett reviewkontext från aktuell epic | E-04 | P0 |
| F-19 | Återför konkret reviewfeedback till samma Worker | F-18 | P1 |
| F-20 | Bind taskgodkännande till granskat underlag | F-19 | P0 |
| F-21 | Sätt task Done efter merge och integrationstester | F-20 | P0 |
| F-22 | Verifiera review och fix till integrerad task | F-21 | P1 |

### Epicacceptans

- [x] **E-05.A1:** En verklig task går genom READY_FOR_REVIEW → CHANGES_REQUESTED → korrigering → APPROVED.
- [x] **E-05.A2:** Tasken synkroniseras och mergeas mot rätt epiccommit och integrationstester passerar innan Done.
- [x] **E-05.A3:** Testfel, konflikt eller ändrat reviewunderlag kan inte ge Done eller använda ett gammalt godkännande.

Epicen följer dessutom den gemensamma definitionen av Done. Acceptansen verifieras genom taskernas underlag och ett samlat prov av epicens resultat.

### Task F-18 Bygg komplett reviewkontext från aktuell epic

**Epic/fas/prioritet:** E-05 / 5 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `6dfd789c-25d6-465b-bb75-a81e4b5d4a34`.

**Körbar:** Ja — E-04 verifierad och Done på main; inga ytterligare externa villkor.

**Källa:** A §§21–22, 39; W §§20, 23. **Berör:** Reviewservice, Git, testkörning, Review.

**Beroenden:** E-04. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera task_review_request. Synkronisera task mot aktuell epic, kör konfigurerade relevanta tester och bygg kontext med taskspecifikation, acceptans, diff, ändrade filer, källor och epicregler. Spara underlagets identitet och båda commits.

**Resultat och kontrakt:** Review går READY_FOR_REVIEW → REVIEWING först när aktuell bas och komplett underlag finns. Konflikt och testfel hindrar godkännandeflödet. Testkommandon kommer från betrodd projektkonfiguration, inte ett fritt shellkommando i agentrapporten.

**Acceptans**

- [x] **F-18.A1:** Granskaren får samtliga specificerade underlag och aktuella task/epic-SHA.
- [x] **F-18.A2:** En task med äldre bas synkroniseras och testas före review; tidigare testresultat ersätter inte det nya provet.
- [x] **F-18.A3:** Konflikt, ofullständig diff eller testfel ger explicit ej-godkännbar review utan merge.

**Verifiering:** Temporärt repository med basändring och konflikt; kontrollerad testprocess med både pass och fail.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start/kontrakt F-18 (2026-10-08):** Task/e05-f18 från aktuell main/epic a0937fa efter E04 Done/PR4/main56c5aff slutverifierad med365tester. Konto/User/Write och beroenden återverifierade. task_review_request blir Integration-only och får enbart egen task samt stabil request_key; inget caller-testkommando/roll/commit/epicregler. Immutable F15-spec och faktisk F16-handoff krävs. Betrodd operatörskonfiguration review_context anger version1 projekt/epic, requirements, acceptans och versionerade repo-källor; saknad/fel context ger inget REVIEWING. F07 sync/ny verifiering återanvänds, native uppdrag/handoff bevaras. Reviewpaketet sparar komplett lossless diff, changed files, lokala källblobbar, testoperation och exakta task/epic-SHA samt context-ID/hash. Fullt aktuellt godkänt testunderlag krävs före REVIEWING; konflikt/testfel/trunkering ger explicit ej-godkännbar context utan approval/leveransmerge/Done. Repeat återanvänder samma giltiga underlag; stale/unknown kräver avstämning eller explicit ny request_key. Schema2/operationsjournal, ingen autonom granskare eller TeamPlayer-produktadapter i denna task. F17:s runtimegate inför F38 kvarstår.

**Worker F-18 READY_FOR_REVIEW (2026-10-08):** Branch task/e05-f18. Komplett journalförd reviewkontext och Integration-only MCP, operator-konfiguration, versionsbundna Git-källor och recovery enligt [kontraktet](docs/review/F-18-kontext.md). 32 riktade review/CLI-tester passerade (68.13 s), 54 befintliga Git-/rapporttester (72.17 s), samt Ruff/build/diff/CLI --check exit0. Verklig Git/SQLite/testprocess/MCP; kontrollerad Herdr/Codex-adapter. Inget produktapproval/leveransmerge/Done eller nytt native Worker-prov påstås. Integration-review, faktisk Task → Epic-merge och samlad verifiering återstår; kriterier/Done markeras först därefter.

**Verifierad leverans F-18 (2026-10-08):** F-18 APPROVED 2129e00bc2e021a70b9687e481e1b52334749beb mot a0937fa70614df5ce0006cb60b4caaead6c5fe8c; diff 69236 bytes/SHA256 7181591fc8ba407b760473fef31a6223f44911c47ac438ca92a99402a2e20640; Task→Epic --no-ff b2410b74fa68e86bda4eb9cf78ea06ab9740eab7, operation 17232e5a-8011-4163-b7dc-ae359ba32263, exakta parents och identisk granskad tree. 32 riktade review/CLI-tester (68.13 s), 54 Git-/rapporttester (72.17 s). På faktisk merge: 397 passed (380.33 s); Ruff/build/diff/CLI exit0. A1: full spec/acceptans, aktuella versionerade källor, lossless diff/changed files och testpins/context-ID. A2: verklig Epic→Task-synk och nya tester före review. A3: konflikt/trunkering/testfel explicit ej-godkännbar utan leveransmerge/Done. Recovery efter verifiering, unknown test utan resend, samtidiga dubbletter och stale epic/config verifierade. Git/SQLite/testprocess/MCP verkliga; Herdr/Codex-adapter kontrollerad. F17:s autonomigate inför F38 består. Sekventiell bootstrap Integration/GitAdapter; inga fabricerade produktruns. E05 Active, egen acceptans0/3 tills samlat verkligt review/fix/integrationsprov. Se [reviewunderlaget](docs/reviews/F-18.md). TeamPlayer Done återläst med korrekt User-tilldelning.

### Task F-19 Återför konkret reviewfeedback till samma Worker

**Epic/fas/prioritet:** E-05 / 5 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `9deec5f8-e93d-4b71-9996-956049931e18`.

**Körbar:** Ja — F-18 verifierad/Done på epic och E-04 Done på main; separat, betrodd runtime finns för det avgränsade provet.

**Källa:** A §§21–22, 31, 39; W §§20–22, 38. **Berör:** Integration-prompt, reviewbeslut, feedbacktransport.

**Beroenden:** F-18. **Externa förutsättningar:** X-01 för det verkliga reviewprovet.

**Arbetsinstruktion för Codex:** Skapa Integration Agent-policy för taskreview och validera granskarens strukturerade beslut. Implementera task_request_changes med numrerade problem och berörda acceptanskriterier. Spara Review och skicka feedback till samma Worker-session.

**Resultat och kontrakt:** CHANGES_REQUESTED behåller Kanban Active och återgår till WORKING när Worker bekräftar korrigeringen. Nya commits kräver ny överlämning och review. Extern beslutspunkt redovisas som blockerare; komplett parkering kopplas in i E-08. Granskaren får inte implementera Worker-tasken eller mergea main.

**Acceptans**

- [x] **F-19.A1:** Ett negativt beslut sparar reviewnummer, commits, feedback och berörda kriterier.
- [x] **F-19.A2:** Korrigeringen görs i samma session, branch och worktree och kan lämnas till ny review.
- [x] **F-19.A3:** Tom feedback, fel task eller Worker som försöker godkänna sin egen task avvisas.

**Verifiering:** Reviewserviceprov med kontrollerad transport och verkligt begränsat review/fix-prov när runtime finns.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start/kontrakt F-19 (2026-10-08):** Task/e05-f19 från verifierad epic ed3f85e efter F18 Done, review2129e00/mergeb2410b7/397tester. Konto/Write/User och beroenden återlästa. Integration-only task_request_changes validerar version1 CHANGES_REQUESTED-beslut mot sparat aktuellt F18 context-ID; problem numreras sammanhängande och hänvisar till befintliga acceptanskriterier. Reviewnummer, exakta SHA och strukturerad feedback sparas före transport. Betrodd runtimebindning, slot, samma native Codex-session/branch/worktree och idle krävs före första dispatch. Korrelerad native ACK krävs före CHANGES_REQUESTED→WORKING; okänd leverans återobserveras utan blind resend eller återställd deadline. Nya rapporter måste komma efter korrektions-ACK och genomgå F16/F18 på nytt. Versionerad Integration-reviewpolicy paketeras; inget reviewer-självimplementation, approval, leveransmerge, Done eller ny Worker-session. Kontrollerade negativa/recoveryprov och separat verkligt avgränsat native fixprov; F17-autonomigate inför F38 består.

**Kontraktsförtydligande F-19 (verkligt prov 2026-10-08):** READY_FOR_REVIEW.tests avser den levererade commiten och ska inte blanda in historiska röda TDD-prov. Tidigare felresultat redovisas ärligt i test_summary/summary. F16:s avvisning av rapporterad testfail bevaras; ingen failure filtreras bort automatiskt. Worker- och korrektionsprompt förtydligas. Första provattempten sparas PARKED/inaktiv efter att harness missat F15-parentcompletion; separat second-attempt använder hela F15 före F16/F18. En explicit, journalförd operatörsfråga för rapportformat kan skickas till samma verifierade redo session utan ny kodtask eller fabricerad ACK/READY.

**Worker F-19 READY_FOR_REVIEW (2026-10-08):** task/e05-f19. 27 review/fix/CLI-tester (94.11 s), 36 kontrakt/prompt-kontroller (6.65 s), Ruff/build/diff/CLI exit0. Verkligt [Herdr/Codex-prov](docs/review/F-19-verklig-korrigering.md): review1/operationcababba0 → samma session/branch/worktree-ACK → korrigerad native commit2b26b470 → nio tester, ny verifierad handoff och F18-context6dafbc49. Konflikt/historiska testclaims/harnessfel avvisas och bevaras; explicit rapportförtydligande, ingen automatisk filtrering. Native test-Worker bekräftat stoppad/slotnull, serverstoppad. A1–A3 styrks av verkligt prov samt separata MCP-/negativa-/recovery-/raceprov. Produktapproval/leveransmerge/Done och F17-autonomigate återstår utanför F19; manuell taskreview och --no-ff Task → Epic/integrationsgate återstår före Done.

**Verifierad leverans F-19 (2026-10-08):** F-19 APPROVED a049fefa49c8fa0927afde7940aa582d0077abdb mot ed3f85e9c6a320d01fd9bcb786907ea80b5db169; full diff 88246 bytes/SHA256 92e7f6a6de854dbba30d6a9bf1e409c697d8be2a5aaacb859d23e0a258caefd8; faktisk --no-ff Task→Epic 22ea85deed1ed9e797fed3fbd4a66b780ee38783, operation d6795829-0531-441d-9175-9616ae0134da, exakta parents och identisk granskad tree. 27 review/fix/CLI-tester (94.11 s), 36 kontrakt/prompt-kontroller (6.65 s). På faktisk merge: 424 passed (460.14 s); Ruff/build/diff/CLI exit0. A1: current F18 context/testpar, Review1/exakta SHA och numrerad criteria-linked feedback före transport. A2: verklig native Worker samma SID01a11bb4, branch/worktree, commit16fd50→2b26b47, korrektionsACKcababba0, nio tester och ny oberoende handoff/context6dafbc49. A3: Worker/främmande context/criteria/slot/session, tom feedback/approval/injektion avvisas via service/MCP. Crash/unknown/no-resend/deadline/race verifierade. Historiskt röd rapport avvisad; explicit ärligt rapportförtydligande, första harnessfel bevarat/inaktivt. Test-Worker fysiskt stoppad innan slotrelease och namngiven testserver stoppad. Git/SQLite/test/MCP och native fix verkliga; negativa runtimeadaptrar kontrollerade separat. F17-autonomigate inför F38 består. Bootstrap Integration/GitAdapter; inga fabricerade produktruns. E05 Active, egen0/3 tills samlat F22-prov och main-integration. Se [reviewunderlag](docs/reviews/F-19.md). TeamPlayer Done återläst med korrekt User-tilldelning.

### Task F-20 Bind taskgodkännande till granskat underlag

**Epic/fas/prioritet:** E-05 / 5 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `5de9046f-4c8b-4f69-ae12-33fc5d213df3`.

**Körbar:** Ja — F-19 verifierad/Done på epic och E-04 Done på main; inga ytterligare externa villkor.

**Källa:** A §§14, 21–22, 39; W §§20, 23–25. **Berör:** Review, policy, versionskontroll.

**Beroenden:** F-19. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera APPROVED som ett beständigt granskningsbeslut från behörig Integration-roll. Kontrollera att allt obligatoriskt underlag finns och att task- och epic-SHA matchar. Ogiltigförklara användbarheten av äldre approval när kod eller bas ändras.

**Resultat och kontrakt:** Reviewhistorik bevaras även när ett godkännande blir inaktuellt. APPROVED är Active och en förutsättning för merge, inte Done. Granskningsunderlag ska koppla tester och acceptans till samma versionspar.

**Acceptans**

- [x] **F-20.A1:** Aktuell review från rätt roll ger APPROVED med versionsbundna referenser.
- [x] **F-20.A2:** Ny taskcommit eller ny epiccommit efter review hindrar användning av gamla approval.
- [x] **F-20.A3:** Workerbeslut, saknat testunderlag och approval för annan run avvisas utan statusframflyttning.

**Verifiering:** Serviceprov med ändrade commits, upprepat approval och förbjudna aktörer i ett temporärt repository.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start/kontrakt F-20 (2026-10-08):** task/e05-f20 från clean epic a651a25 efter F19 Done/reviewa049fef/merge22ea85d/424tester. Write/User blitterbot och beroenden återlästa. Integration-only task_approve tar egen task, stabil request_key och version1 APPROVED-beslut med sparat F18 context-ID, meningsfull summary och alla befintliga acceptanskriterier i verified_criteria; inga caller-SHA/testbooleans/roller. Gemensam aktuell contextvalidering återanvänds av negativt/positivt beslut och binder immutable spec, kompletterande källor, komplett diff och verklig verifieringsoperation till exakt task/epic-par och operator-konfiguration. Parentintent och authenticated reviewerprincipal sparas före F07:s review/APPROVED; delvis sparad review återläses med samma nyckel. Positivt/negativt beslut får inte samtidigt ta över samma Reviewing-task med oavstämd parentoperation. Approval binds till context-ID, review-ID, test-ID, task/epic-SHA och verifierad kriterielista; historik bevaras när source/base/config ändras, men användbarheten verifieras mot aktuella fakta och stale avvisas. APPROVED förblir Active/slotheld; inget merge, Done eller slotrelease i F20. Schema2/journal, strict MCP och kontrollerade Git/SQLite/recovery/raceprov; samlat native approve/mergeprov i F22. F17-runtimegate införF38 består.

**Worker F-20 READY_FOR_REVIEW (2026-10-08):** task/e05-f20. 27 approval/CLI-prov (78.43 s), 73 approval/changes/review/Git-prov (190.70 s) samt tre prov av senaste approval/recovery/race-underlaget (14.69 s) passerar. Ruff/build/diff/CLI exit0. A1: authenticated Integration/current complete context och beständiga review/test/SHA/criteria-referenser, Active/slotheld utan merge/Done. A2: ny task/epiccommit eller operator-konfiguration avvisar äldre approval med historik bevarad. A3: Worker/främmande run/context, saknat test/handoff, ofullständig criteria, injicerade bevis och ändrad retry-identitet avvisas. Crash efter faktisk APPROVED före parentcheckpoint återhämtar samma review; exklusiva positiva/negativa beslut och konkurrerande retries verifierade. Verkligt Git/SQLite/testprocess/MCP, kontrollerad runtimefixture; samlat native mergeprov F22 och F17-autonomigate införF38 kvarstår. [Kontrakt/recovery](docs/review/F-20-godkannande.md). Review/--no-ff Task→Epic och samlad integrationsgrind återstår före Done.

**Verifierad leverans F-20 (2026-10-08):** F-20 APPROVED e7e917c2510fee88558c98e0bd721b408094eeff mot a651a254c455b7361b10ec359a12bce5dd5dbe02; full diff 56464 bytes/SHA256 13ac7f81ee4c78cecb14201230c82cdf62588e390c53f542b62701e6b5593d54; faktisk --no-ff Task→Epic 9d6cadb5f80a636381eaafcdb59da524b2ab6763, operation 0bab8481-6d24-4a0b-94d2-6c338e6b4cd4, exakta parents och identisk granskad tree. 27 approval/CLI-prov (78.43 s), 73 approval/changes/review/Git-prov (190.70 s) och tre senaste proof/recovery/race-prov (14.69 s). På faktisk merge: 445 passed (540.48 s); Ruff/build/diff/CLI exit0. A1: authenticated Integration, komplett senaste immutable spec/context/sources/diff/handoff/aktuell testoperation; Review/parent/reviewer/context/test/SHA/criteria pins, Active/slotheld utan merge/Done. A2: nya task/epiccommits eller operator-konfiguration hindrar historisk approval med historik bevarad. A3: Worker/främmande run/context, saknat test/handoff, ofullständig criteria och injicerade proofargument avvisas utan framflyttning. Partial-review recovery, exakt samma nyckel/reviewer/decision, positivt/negativt race och concurrent idempotens verifierade. Verkligt Git/SQLite/testprocess/MCP; runtime kontrollerad fixture, samlat native approval/mergeprov F22. F17-autonomigate införF38 består. Bootstrap Integration/GitAdapter-undantag utan fabricerade produktruns. E05 Active, egen0/3 tills F22 och main-integration. Se [reviewunderlag](docs/reviews/F-20.md). TeamPlayer Done återläst med korrekt User-tilldelning.

### Task F-21 Sätt task Done efter merge och integrationstester

**Epic/fas/prioritet:** E-05 / 5 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `e931598a-4fa5-488e-aeea-0db91a570bdd`.

**Körbar:** Ja — F-20 verifierad/Done på epic och E-04 Done på main; inga ytterligare externa villkor.

**Källa:** A §§21, 30, 39; W §§24–26, 39–40. **Berör:** task_merge, Git, verifieringsprocess, taskstatus.

**Beroenden:** F-20. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Koppla versionsbunden approval till Git Managers taskmerge. Kör integrationskontroller på det integrerade resultatet, spara underlag och sätt DONE först vid framgång. Stoppa Worker och använd säker cleanup enligt resurspolicyn; synkning till TeamPlayer tillkommer i E-06.

**Resultat och kontrakt:** APPROVED → MERGING → DONE kräver faktisk merge-SHA och verifieringsresultat. Fel efter merge sparas och blockerar Done; avstämning kan verifiera om utan andra merge. Slotrelease kräver bekräftad inaktiv Worker. Äldre review används inte om mål-HEAD har ändrats.

**Acceptans**

- [x] **F-21.A1:** Godkänd task mergeas en gång och får DONE först efter godkända integrationstester.
- [x] **F-21.A2:** Ett fel efter Git-merge behåller merge-SHA men ger inte DONE eller osäker cleanup.
- [x] **F-21.A3:** Återförsök av känd merge verifierar befintligt resultat utan extra merge eller Worker.

**Verifiering:** Git/serviceintegration med fel före merge, efter merge, under test och under sessionsstopp.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start/kontrakt F-21 (2026-10-08):** clean task/e05-f21 från aktuell epic f808c97 efter F20 Done/reviewe7e917c/merge9d6cadb/445tester. Write/User/tilldelning/Done-beroenden återlästa. Integration-only task_merge anger eget tasktarget, stabil request_key och separat verification_key för ett explicit integrationstestförsök. F20:s slutförda aktuella approval och full reviewkontext återkontrolleras inom Git Managers kritiska mergeoperation; parentintent sparar autentiserad utförare, immutable approval/context/test/SHA-referenser före faktisk --no-ff Task→Epic. Endast en oavstämd taskleverans per epic. Känd merge återverifieras via journal, operationstagg, parents och ancestry utan att begära gamla premerge-HEAD som aktuell epic eller skapa extra merge/Worker. Operatörens betrodda test-argv körs på exakt merge-SHA i epicen med minimal miljö; SUCCEEDED kräver oförändrat rent source/target/resultat. Misslyckat eller okänt test återkörs inte med samma verification_key; explicit ny nyckel kan verifiera samma merge på nytt. F13 får ett separat leveransstopp, validerat mot faktisk merge och godkänd eftertestoperation, som bevarar MERGING och frigör slot först efter bekräftad fysisk inaktivitet. Done efter återkontroll av merge/test/stopp; partiellt fel sparar merge-SHA och lämnar ej-Done. F09-cleanup är ett separat explicit anrop efter Done med verklig F13-inaktivitetsprobe; retention behåller worktree tills sådant anrop, branches och all historik bevaras. Ingen TeamPlayer-produktadapter föreE06, main-merge eller långlivad Integration Agent. Verkligt Git/SQLite/test/MCP med kontrollerad runtime; samlat native flöde iF22 och F17-autonomigate införF38 kvarstår.

**Worker F-21 READY_FOR_REVIEW (2026-10-08):** task/e05-f21. Tre approval/delivery/reopen/cleanup/test-retry-prov (54.61 s), tio unknown-test/exit-loss/changed-proof/runtime-prov (273.48 s), 32 F13/CLI-regressioner (81.82 s), två senaste ordnings-/exit-recovery-prov (30.68 s) passerar. Ruff/build/diff/CLI, dokumentlänkar och paketerad policy exit0. 13 tidigare serviceprov passerade före concurrencyreview-fix; simulerad global klocka fastnade i harness, ägda testprocesser stoppades (143) och verklig tresekundersgräns används. Konkurrerande retry kan ge begränsad DELIVERY_BUSY; samma nycklar återfinner exakt en merge/test/exit/Done. A1 verifierad --no-ff/current F20/F18/test/runtime-before-merge, faktisk eftertest-SHA och bekräftat stopp/slotrelease före Done. A2 test-/proof-/runtimefel bevarar merge/slot/worktree och ej-Done. A3 processförlust efter Git, test och fysisk exit samt omstart/idempotens återanvänder resurser; explicit ny testnyckel återverifierar samma merge. Riktig Git/SQLite/testprocess/MCP; runtime/processer kontrollerade, verkligt samlat native flöde F22 kvarstår. F09-retention och faktiskt kopplad inaktivitetsprobe för explicit cleanup; F17-autonomigate införF38 består. [Kontrakt/recovery](docs/review/F-21-leverans.md). Aktuell review, bootstrap --no-ff och full faktisk merged regression återstår före Done.

**Verifierad leverans F-21 (2026-10-08):** F-21 APPROVED 9a064d092eb7b9401bce9abe93ca57d018b55f5e mot f808c97c7314ab169c068fd00ca29606c262ab5c; full diff 74451 bytes/SHA256 2e04501004371df3790c1cb24381e90bcd741f65f88dc996e58c9bd24da4ed8c; faktisk --no-ff Task→Epic 4486d108a3dbfed53f9e0ef38430f19e315a905f, operation ba09fa2a-dbe5-4e95-b735-8ae31e607025, exakta parents och identisk granskad tree. Tre current delivery/reopen/cleanup/retry-prov (54.61 s), tio negative/recovery/runtime-prov (273.48 s), 32 F13/CLI-prov (81.82 s) och två senaste ordering/physical-exit-recovery-prov (30.68 s). På faktisk merge: 469 passed (957.77 s), exit0; Ruff/build/diff/CLI och paketerad policy/dokumentlänkar exit0. A1: slutförd aktuell F20/F18 approval/context/test/authenticated principal och faktisk idle/unik slot före kritisk --no-ff, självständigt merge-SHA-test och bekräftat fysiskt generationsbundet stopp före slotrelease/Done. A2: eftertestfel/okänt testutfall/ändrade proof/HEAD och kvarvarande processer bevarar faktisk SHA, slot/worktree/historik och ej-Done; ingen cleanup på osäkrat arbete. A3: crash efter Git/test/physical exit och omstart återanvänder merge/test/session; failed/unknown test kräver explicit ny verification_key för omprov på samma merge. Exklusiv epicleverans, current config/context digest och kontrollerat concurrent Busy/retry. F09 explicit cleanup med faktisk F13-inaktivitetsprobe bevarar branch/run/session/review/mergehistorik; default behåll worktree. Testharness globala clock-loop och bounded-lock-race dokumenterade/korrigerade; inga produktkrav kringgås. Verkligt Git/SQLite/testprocess/MCP, kontrollerad runtime/processfixture; samlat native flöde F22 och F17-autonomigate införF38 kvarstår. Bootstrap Integration/GitAdapter-undantag utan fabricerade produktruns. E05 Active, egen0/3 tills F22/slutreview/main-integration. Första fulla merged grinden: 468 passed/1 failed (1079.68 s), befintligt concurrent Worker-report-prov REPORT_UNVERIFIED utan fångad rotorsak. Exakt samma SHA: isolerat diagnostikprov 1 passed (11.01 s), därefter hela grinden återkörd med diagnostik till resultatet ovan. Ingen kod/acceptans/testgräns eller merge ändrades mellan dessa grindar; rotorsaken till första intermittenta felet är inte bevisad. Se [reviewunderlag](docs/reviews/F-21.md). TeamPlayer Done återläst med korrekt User-tilldelning.

### Task F-22 Verifiera review och fix till integrerad task

**Epic/fas/prioritet:** E-05 / 5 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `875b4e3d-e3de-40ae-bb76-6aee5e8705c2`.

**Körbar:** Ja — F-21 verifierad/Done på epic, E-04 Done på main och X-01 verifierad för separat namngiven native testserver/ofarligt repository. F17-autonomigate införF38 kvarstår.

**Källa:** A §§20–22, 39; W §§19–26. **Berör:** Verkligt testflöde, dokumentation.

**Beroenden:** F-21. **Externa förutsättningar:** X-01 och en liten testtask vars acceptansfel kan verifieras oberoende.

**Arbetsinstruktion för Codex:** Kör en liten verklig task med ett avsiktligt tydligt acceptansfel, begär korrigering, granska på nytt och integrera. Dokumentera taskhistorik, båda reviews, testkommandon och merge-SHA. Prova också en task med blockerande testfel.

**Resultat och kontrakt:** Samma Worker används för korrigeringen. Reviewen körs via Integration-policy från F-19; den fullständiga långlivade epicruntime kommer i E-09. Main-merge ingår inte i detta prov.

**Acceptans**

- [x] **F-22.A1:** Första review ger konkret CHANGES_REQUESTED och andra review godkänner den korrigerade committen.
- [x] **F-22.A2:** Tasken når Done med rätt merge och testunderlag; main är oförändrad.
- [x] **F-22.A3:** Blockerande testfel hindrar merge/Done enligt det steg där felet uppstår.

**Verifiering:** Verkligt Herdr/Codex-prov i ofarligt repository med sanerad review- och commitrapport.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start/kontrakt F-22 (2026-10-08):** F21 Donev7 efter faktisk merge4486d108 och full omgrind469pass957.77s; E04 Done på main. Write/get_me/User-ägare verifierade. Bootstrap task/e05-f22 från aktuell epic77b43c8322b5e9b56652505abcb6d6449c6237a1. Första add_worktree-anropet saknade explicit branch_exists och gav TypeError utan sidoeffekt; taskstatus plockades innan branchförberedelsen slutförts. Detta ordningsfel avstämdes direkt: nytt korrekt GitAdapter-anrop skapade/verifierade ren branch/path/bas före någon kodändring. Ingen produkt-run/ägarskap fabriceras.

Provet använder användargodkänt ofarligt repo, separata f22-probe/f22-epic/run/task-ID:n och namngiven server hc-f22-20261008, högst en fysisk Worker. En avsiktlig granskningsdraft normaliserar med overridebar str.split och redovisar den kända begränsningen; faktisk oberoende subclass-regression reproducerar acceptansfelet. READY_FOR_REVIEW är reviewöverlämning, ingen falsk fullacceptans eller approval. Integration följer paketerad F19-policy, konkret negativ review genom F19, samma-session-ACK, korrigerad native rapport och F18 nytt fullständigt context/test; F20 positiv review endast för alla faktiskt verifierade kriterier, F21 faktisk merge/eftertest/fysiskt stopp före Done. Separat native task efter frigjord slot möter operatörens fördeklarerade oberoende testfel, vilket ska hindra READY/delivery/Done; dess runtime stoppas säkert och historiken bevaras. Produktservices används för alla fixture-kritiska operationer. Main-SHA kontrolleras före/efter; ingen fixture-main-merge. Retention behåller worktrees/branches/state/full privat nativejournal; sanerat spårbart underlag i docs/review. Native Workers behöver inte direkt anropa MCP i detta manuellt drivna fas5-prov; långlivad Integration-session finns först i E09 och F17-autonomigate införF38 kvarstår.

**Worker F-22 READY_FOR_REVIEW (2026-10-08):** task/e05-f22. Verkligt Herdr0.9.3/Codex i godkänt ofarligt repo, en Worker åt gången. Draft9a7bc990 mot epicbas e90b68ce: oberoende subclass-regression exit1, konkret CHANGES_REQUESTED e9826cf2 och korrelerad ACK i samma session01a11c29-16f7-73f1-a963-a45ffdb22ad3. Korrigerad009f3dd0/tio tester/regressionexit0, ny native report/context1a62e963 och full granskning; APPROVED f7533833. F21 faktisk --no-ff merge77abb664, självständigt merge-test d00fb45d exit0 och fysiskt stopp e16b9614 före slotrelease/Done. ReplayEXISTING, exakt en merge. Separat task14faff65 source54ec8302: verkligt independenttest b2063920 exit23/FAILED/TEST_FAILED, rapportnekad och same-key återläsning utan extra test, ingen READY/review/merge/Done. F13stopp02f8055c lämnarPARKED/Attention utan slot med bevarade resurser. Main före/efter7ce621ad oförändrad. Båda Workers bekräftat inaktiva, endast ägd namngiven testserver stoppad. Harness syntax/lint och evidensexport TypeError (get_operations saknatkind) korrigerade; produktutfallet redan journalfört, inga produkter/acceptanser kringgådda. Guard nekar verkliga utvecklingsrepot före sidoeffekt; Ruff/build/diff/CLI/dokumentlänkar/evidenskonsistens exit0. [Återkörning och gränser](docs/review/F-22-native.md), [sanerad evidens](docs/review/F-22-prover.json). Full privat journal behålls i ignorerad probe; ingen cleanup. Operatörens Integration driver produktservices, ingen långlivad Integration Agent eller native Worker-MCP-kall; F17-autonomigate införF38 kvarstår. Egen bootstrap review, Task→Epic-merge och integrationens grindar återstår före F22Done.

**Verifierad leverans F-22 (2026-10-08):** F22 APPROVED 7f5b148a81af00a67de462cb1c147cf67e8c9635 mot 77b43c8322b5e9b56652505abcb6d6449c6237a1; full diff 50528bytes/SHA256 c6a8a789629e7d72354257c7b721ae03e1de3772e502c685367810e8392941c7, operation c6af9a03-fea1-47dc-8557-3a502f545531. Faktisk bootstrap Integration/GitAdapter --no-ff Task→Epic 944f86586ca147a19c1667a0e05d9ddc7936e6a1, exakta parents och identisk granskad tree, utan fabricerade produktruns. På faktisk merge:10CLItester passerade2.50s, Ruff/build/diff/CLI/fixtureguard/dokumentlänkar och public/nativejournal-identity/verifierhash/evidenskonsistens exit0. NativeA1: initial9a7bc990→corrected009f3dd0, regression1→0, tio tester, sammaSID01a11c29-16f7-73f1-a963-a45ffdb22ad3 och reviewsCHANGES_REQUESTED/APPROVED. A2: faktisk produktfixture-merge77abb664/posttest0/physicalstop före Done, replayEXISTING/enmerge; main7ce621ad oförändrad. A3: separat verklig Worker/source54ec8302, independenttestexit23/FAILED, rapportnekad/ingenReady/merge/Done; återläsning utan extra test, säkertPARKED utan slot/historikförlust. BådaWorkersfysisktinaktiva och endast ägd testserverstoppad. Applikationskod/tester/beroenden oförändrade sedan F21:s fulla actualmergegrind469pass957.77s; F22egenverifiering är nativeprov/harness/dokumentation. E05egenacceptans3/3 från nativekedjan och tidigare versions-/felprov, förblirActive tills samlad verifiering/slutreview/PR/mainmerge. Ingen långlivadIntegration/nativeWorkerMCP-claim; F17autonomigate införF38 kvarstår. TeamPlayer Done återläst med korrekt User-tilldelning. [Slutreview](docs/reviews/F-22.md).

**Coordinator/verifierad slutleverans E-05 (2026-10-08):** Coordinator E05 APPROVED 4a046ea7b77319629eba5187063dc6c0fde77064 mot a0937fa70614df5ce0006cb60b4caaead6c5fe8c; komplett diff 316746bytes/SHA256 a7efbffc20031a06a01fe4989344e3a748517b3a5240b5ea8dd9cb08892f7f7a, operation b738935e-9e91-4e18-93f2-87b932f7ad00,43filer. Samlad epicgrind469pass681.55s och Ruff/build/diff/CLI/dokumentlänkar/exakta paketeradepolicyer exit0. PR https://github.com/johanLstang/HerdrCoordinator/pull/5, faktisk GitAdapter-bootstrap --no-ff mainmerge 9d16c7fd41825fc18927fcc00fca9e4138c1cab8, exakta parents(a0937fa70614df5ce0006cb60b4caaead6c5fe8c,4a046ea7b77319629eba5187063dc6c0fde77064) och identisk granskad tree; ordinaryfast-forwardpush utanforce, remoteHEAD och PRmerged/closed/exaktmergeSHA återlästa. På faktisk main: 469 passed (684.75s), exit0; övriga grindar/policypaket/länkar/rättimportkälla/rentworktree passerar. AllaF18–F22Done med färsk nativeUser/tilldelningsavstämning; egenacceptans3/3. A1 nativeF22CHANGES_REQUESTED→samma-sessionACK→korrigerad009f3dd0→färsktcontext/test→APPROVED. A2 nativeTaskEpic77abb664/posttest0/currentGenerationphysicalexit→slotrelease→Done, replayEXISTING/ingenextramerge/mainfixture7ce621adoförändrad. A3 separat nativeindependenttest23 nekadReady/merge/Done och säkertPARKED, samt F18–F21 stale/context/config/role/unknown/test/exit/recovery-prov. NativeWorkersfysisktinaktiva/testserverstoppad, retention bevarar fixturebranches/worktrees/session/state; ingencleanup. Ingen schemamigration; operatorIntegration föreE09, ingen directnativeWorkerMCP-claim. F17autonomigate införF38 består. FörstaF21fullgrind468pass/1intermittentWorkerReportfel1079.68s/okändrotorsak; isolerat1pass11.01s +sammaSHAfull469pass957.77s utan kod/testgräns/mergeändring; nu även aktuellepicfull469pass681.55s. Samtliga utfall sparade ärligt. BootstrapGitAdapterundantag utanfabriceratproduktägarskap. TeamPlayerepicDone och beskrivning återlästa; E06/F23 nästa prioriterade kandidat från verifieradmain. [Slutreview](docs/reviews/E-05.md). Tidigare PR/main-väntan är avslutad historik.

## Epic E-06 Spegla arbetsflödet i TeamPlayer

**Fas:** 6. **Prioritet:** P1. **Kanban-status:** Done. **TeamPlayer Epic-ID:** `e779c93c-7f75-43e0-97ed-53373bb0fd66`.

**Körbar:** Nej — samtliga F23–F26 granskade/Done; E06 slutgranskad, mergad och slutverifierad på main. **Beroende:** E-05 Done på main.

**Källa:** A §§6, 11, 16, 23, 40; W §§5, 9, 13–18, 39.

### Resultat och omfattning

Operatören kan välja arbete från TeamPlayer och se rätt arbetsstatus, blockerare och verifieringsreferenser utan att tekniska runs går förlorade.

**Ingår:** Verifierat MCP-adapterkontrakt, projekt/epic/task-läsning, beroenden, statusskrivning och återförsökbar synk. **Utanför:** Full scheduling, parkering och automatiskt val av flera epics.

**Gemensamma regler:** tillämpa samtliga sex kontrakt ovan och de ingående taskernas förvillkor. **Risk och beslutspunkt:** Externa schema- och statusnamn ska verifieras i F-23. TeamPlayer och SQLite/Git saknar gemensam transaktion; F-25 behöver beständiga väntande skrivningar.

### Tasks och beroenden

| Task | Leverans | Taskberoenden utöver epicens beroende | Prioritet |
| --- | --- | --- | --- |
| F-23 | Verifiera TeamPlayer projekt och MCP kontrakt | E-05 | P1 |
| F-24 | Läs epics tasks och beroenden till domänmodellen | F-23 | P1 |
| F-25 | Synkronisera status och kommentarer utan nya sidoeffekter | F-24 | P0 |
| F-26 | Verifiera TeamPlayer kopplingen på en testepic | F-25 | P1 |

### Epicacceptans

- [x] **E-06.A1:** En testepic och dess tasks kan läsas med riktiga ID:n, kriterier och beroenden.
- [x] **E-06.A2:** Tasks får Active/Attention/Done och epics Planned/Active/Done på verifierade domänhändelser med rätt ansvarig roll; påbörjade epics behåller Active fram till verifierad main-leverans.
- [x] **E-06.A3:** Avbruten TeamPlayer-skrivning återförsöks utan att start, merge eller kommentar dupliceras.

Epicen följer dessutom den gemensamma definitionen av Done. Acceptansen verifieras genom taskernas underlag och ett samlat prov av epicens resultat.

### Task F-23 Verifiera TeamPlayer projekt och MCP kontrakt

**Epic/fas/prioritet:** E-06 / 6 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `6dd3f8a2-cfcf-4483-a124-944804a5f65f`.

**Körbar:** Nej — levererad; E05 Done/main9d16c7f +469sluttester, aktuellmainmetadata84fb77a; X02 verifierad: Write/get_me och separat testepic8051e9de-f4dc-4277-8f80-62b1c36c4690.

**Källa:** A §§6, 40; W §§5, 9, 13, 39. **Berör:** TeamPlayer-adapterkontrakt, testprojekt.

**Beroenden:** E-05. **Externa förutsättningar:** X-02: TeamPlayer MCP och en tillgänglig testepic med avsedd behörighet.

**Arbetsinstruktion för Codex:** Verifiera MCP-anslutning, projektidentitet, epic/task-schema, acceptansfält, beroenden, statusar, kommentaroperationer och tillgängliga create/reopen-operationer inför epickorrigering. Dokumentera exakta verktygsnamn och konton/roller som adapterkonfiguration; anta ingen utförare från den äldre projektguiden.

**Resultat och kontrakt:** Börja i en särskild testepic/testmiljö. Verifiera eventuell pagination, taskhierarki och hur Planned/Active/Attention/Done representeras. Separera läsbehörighet från skrivrättigheter och förvara credentials externt.

**Acceptans**

- [x] **F-23.A1:** Rätt testprojekt och epic identifieras med verifierade externa ID:n.
- [x] **F-23.A2:** Varje nödvändig läs/skrivoperation har verifierat schema och behörighet eller konkret blockerare.
- [x] **F-23.A3:** Acceptans och beroenden kan återges utan att data tappas eller credentials loggas.

**Verifiering:** Avgränsade verkliga MCP-prov mot testepic med sanerade request/resultatexempel.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start F-23 (2026-10-08):** alla fem F18–F22beroenden Done, E05 Donev17/PR#5/main9d16c7f/469sluttester684.75s; currentmainmetadata84fb77a. Write/get_me/User-ägare verifierade, ren task/e06-f23 från aktuell epic06388a5 före nativeplock Pending→InProgressv2. E06 Active, separat fixture8051e9de-f4dc-4277-8f80-62b1c36c4690 återläst. Actual MCP-katalog/anslutning/schema/behörighet/projekt och fixture-prover utförs; ingen produkttransport/scheduling eller statussynkservice före F24/F25. Alla fixturetasks tilldelas verifierad User105f26a7-0648-438d-94fd-3260ac3af4ee; inga andra projekt ändras, IDs/historik bevaras, inga credentialvärden i underlag.

**Worker READY_FOR_REVIEW (2026-10-08):** verklig MCP/SDK2.3.0/protokoll2025-11-25, full16verktygskatalog, fixture8051 med två Usertasks/förlustfriUnicode/beroende. StatusCAS/stale-rejection, idempotent create/repeat/noextraevent, epicstatus/description/readback samt missingtask/wrongproject avvisade. Native kommentar/delete/reopen/dependency-edit saknas; beskrivningshändelser explicit kontrakt inför F25, inga produktservices eller falseDone. Ruff/build/diff/CLI/länkar/JSON och actualverify/fixturereplay exit0. Integrationreview/merge/gate återstår; underlag [F23](docs/teamplayer/F-23-kontrakt.md) och [proof](docs/teamplayer/F-23-prover.json).

**Integration Done (2026-10-08):** review8bc25170006902d14d0989f7fff48d5bce8fdded mot06388a5cd8d64b8b6c978cef6fc3872eb9571696; full53701bytes/SHA2563d6f65217d8f891720cd33ed4c8cb3f6079b589d31ce716c23e03c919977e911. Faktisk GitAdapter--no-ff173b7f6fbe80dc19278e60add640962af63ba12f/exaktparents/tree. Actualmerge23startup/CLItests8.24s +Ruff/build/diff/CLI/länkar/JSON/native-readback exit0. NativeDonev5, acceptans3/3; [review](docs/reviews/F-23.md). Inga produktservices föreF24/F25, E06Active/egen0av3.

### Task F-24 Läs epics tasks och beroenden till domänmodellen

**Epic/fas/prioritet:** E-06 / 6 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `7a9a311f-5f20-4247-9ef7-a5e5c57e39bc`.

**Körbar:** Nej — levererad; F23 Done/taskmerge173b7f6 och verifierat läskontrakt/X02; E05 Done på main.

**Källa:** A §§6, 18, 40; W §§5, 9, 28. **Berör:** TeamPlayer-adapter, taskinmatning, externa ID-kopplingar.

**Beroenden:** F-23. **Externa förutsättningar:** X-02 och verifierat läskontrakt från F-23.

**Arbetsinstruktion för Codex:** Implementera get_epic, get_epic_tasks, get_task_dependencies och läsning av kandidater för senare epicval. Mappa externa fält till validerade domänobjekt och bevara prioritet, acceptans, källor och lokala ID-kopplingar.

**Resultat och kontrakt:** TeamPlayer är källa för arbetsstatus; SQLite behåller runtime. Alla sidor hämtas enligt verifierat API. Fel projektkoppling, saknad acceptans, okänt beroende eller cykel gör berört arbete ej körbart med konkret orsak. Läsning startar inga Workers.

**Acceptans**

- [x] **F-24.A1:** En testepic med flera tasks återges komplett med prioriteringar, acceptans och beroenden.
- [x] **F-24.A2:** Pagination och upprepad läsning tappar eller duplicerar inga tasks.
- [x] **F-24.A3:** Fel projekt, beroendecykel eller borttagen task avvisas/flaggar berört arbete utan automatisk start.

**Verifiering:** Adapterprov med kända sidresultat och felaktig graf samt verklig läsning av testepicen.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start F24 (2026-10-08):** User/Write och samtliga6taskberoendenDone verifierade, E05Donepåmain/F23Done+review173b7f6; ren task/e06-f24 från aktuellren epic64c2e03. Native Pending→InProgressv2 före kod. E06 Active. Endast läsadapter/validerad graf, inga Workers/start/statuswrites.

**Worker READY_FOR_REVIEW (2026-10-08):** frysta externa boardmodeller/explicit local-ID/sourcebindning, read-only MCPtransport/provider, fullgraf/repeatedreads/graphissues; ingen runtime/state/statuswrite. 113relevanta tester14.40s inkl riktig in-processMCP/tvåkatalogsidor och negativa fall. Riktig produktadapter13epics/52tasks/nativefixture2tasks/lossless/binding/listget/repeat, dependencyNotDone korrekt. Ruff/build/diff/nativeexit0; [läsning](docs/teamplayer/F-24-lasning.md)/[proof](docs/teamplayer/F-24-prover.json). Taskintegration/mergegrind återstår.

**Integration Done (2026-10-08):** review4692b8e3b9099992fa80d110b944b1ebc6289990 mot64c2e0303c992a8cf7de8a36fbd9e096d7abf92d; full60072bytes/SHA256ae31706b8c9c46dfe1af447632f1fcbaf142f5a97058f2b7d7fb61b945c4ea49. Faktisk GitAdapter--no-ff eef679e5996209c774faa57d18a9e9c4beebde9d, exaktparents/tree. Actualmerge113tests14.01s +Ruff/build/diff/CLI/länkar/package/native/publicverify exit0. NativeDonev3 eftergrind, acceptans3/3; [review](docs/reviews/F-24.md). E06egenA1verifieradviaProduktReader, Active1av3; F25nästa.

### Task F-25 Synkronisera status och kommentarer utan nya sidoeffekter

**Epic/fas/prioritet:** E-06 / 6 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `7ab4a0ac-405d-4905-bc46-a2d5f0431c86`.

**Körbar:** Nej — verifierad och integrerad till E06; ingen återstart.

**Källa:** A §§6, 16, 23, 30, 40; W §§15–18, 24–25, 39–40. **Berör:** TeamPlayer-adapter, väntande skrivningar, statuspolicy.

**Beroenden:** F-24. **Externa förutsättningar:** X-02 och skrivkontrakt från F-23; avstämningsstöd måste vara verifierat.

**Arbetsinstruktion för Codex:** Implementera rollstyrd set_task_status, set_epic_status och kommentarer med beständiga synkavsikter. Tasks får Active efter startbekräftelse, Attention vid verifierad blockerare och Done efter taskmerge/verifiering. Epics får Planned före start, Active vid Coordinator-start och genom review/hinder/väntan på main-integration, samt Done först efter samlad acceptans/slutreview/main-merge/slutverifiering. Använd update_epic_status med färsk list_epics-version och mappa Pending/InProgress/Done till Planned/Active/Done. Spara retryläge och referens till domänhändelsen.

**Verifierat MCP-kontrakt F23:** saknat fristående kommentarverktyg; logiska kommentarer blir markerade beskrivningshändelser via update_task_details med färsk get_task-version, stabilt event-ID/innehållsdigest och readback. Bevara manuell text; okänt/avvikande utfall kräver avstämning. Ingen native kommentar- eller reopen-kapabilitet fabriceras. Se [F23-kontrakt](docs/teamplayer/F-23-kontrakt.md).

**Resultat och kontrakt:** Integration initierar taskskrivning och Coordinator epicskrivning. Externt fel efter lokal framgång återförsöker endast TeamPlayer-steget. Okänt kommentarutfall avstäms med verifierad dedupliceringsmekanism; om API saknar den används dokumenterad readback eller Attention. Manuellt ändrad Kanban ger avvikelse, inte bevis för merge. Epic-Done kräver dessutom explicit SHA-bunden komplett checklista via register_epic_review(verified_criteria=...), aktuellt verifierat scope och native tasks Done; äldre review utan checklista räcker inte. F40 använder detta reviewkontrakt vid Coordinatorns slutreview.

**Acceptans**

- [x] **F-25.A1:** WORKING, BLOCKED/PARKED och DONE ger rätt taskstatus med orsak eller merge/testreferens; epicen är Planned före start, Active under arbete/review/hinder och väntan på main-integration, och Done först efter verifierad main-merge med samlad acceptans/slutreview.
- [x] **F-25.A2:** Nätfel efter lokal merge ger väntande synk och återförsök utan ny merge.
- [x] **F-25.A3:** Worker kan inte skriva status och upprepad samma kommentarhändelse ger inte flera identiska kommentarer.

**Verifiering:** Adapterprov med fel före/efter externt svar samt verkliga statusskrivningar i testepicen.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Start F25 (2026-10-08):** rättWrite/User och samtliga6taskberoendenDone verifierade, E05Donepåmain/F24Done+revieweef679e/113tests14.01s/nativeReaderPASS. Ren task/e06-f25 från renaktuell epice235a21 före nativePending→InProgressv5. E06 Active/egen1av3. Worker implementerar beständig rollbunden status/history-sync enligt verifieratF23kontrakt; inga privata credentialvärden eller fabricerade Git/runtimebevis.

**Worker-verifiering F25 (2026-10-08):** 91 sync/writer/MCP/startup-test passerade291.33s; separat129 reader/writer/persistence/state/epicintegration passerade104.95s; efter skärpt scopekontroll6 epicacceptansfall passerade51.67s. Ruff/build/configCLI/diff/länkar/paketerade moduler PASS. Native fixture63cebf13: faktiskF22-backup, task2eabe2f5 Donev3/taskcfe70b9f NeedsInputv3/epicActivev4, injicerat förlorat klientsvar efter riktig Donewrite→Pending→readback→en historikhändelse, oförändrad Git/runtimejournal. Återläsning/replay PASS; inget nytt Worker-start/merge. Tre första testfixturfel och en ruff-borttagen fixtureimport samt fel förväntad F05-resultattyp rättades utan sänkta grindar; senaste kontroller gröna. Sourceleverans väntar Integration-review/Task→Epic och postmergegate; lokal och TeamPlayer-task fortsattActive. [API och avstämning](docs/teamplayer/F-25-synk.md), [native underlag](docs/teamplayer/F-25-prover.json).

**Integration/fix F25 (2026-10-08):** första --no-ff Task→Epic3fe0568aacc7d1fe1b5908b91b57d0c7384502c7, review6f851a4→e235a21/full111799bytes/digest199822c5;204tests367.53s samt native via faktiskEpicmodul/Ruff/build/CLI/diff/links/package PASS. Granskning hittade F13:s legitima stoppalias: tasken behåller Active medan exakt park-/leveransstop-ID införs och omverifieras. Integration synk Epic→Task7bc3525, inga fabricerade runbevis eller upprepningar av tidigare merge. Workerfixens12 berörda test passerade82.34s, nativeåterläsning samt Ruff/build PASS. Ny fixreview/merge och berörda postmergegrindar återstår före Done.

**Slutleverans F25 (2026-10-08):** source589631efc4f16b3360d5749bdde9f60ac82547bf mot aktuellEpic3fe0568aacc7d1fe1b5908b91b57d0c7384502c7; fixdiff5882bytes/SHA25626f0d38870b218c80f06ea1fa233637192d4d8fa02937d886ae323424b4aeff2. Godkänd Integration-review och faktisk --no-ff Task→Epicde46d0febca95519d32526085dba1f67c235e4ae med exakta parents och granskad tree. Ursprunglig full14fildiff111799bytes/199822c5 och Taskmerge3fe bevaras; särskild Epic→Task-synk7bc före aliasfix. Faktisk slutmerge12 relevanta tests83.58s samt native produktmodul/Ruff/build/configCLI/diff/länkar/paketerad stop-ID-grind PASS; ursprunglig merge204tests367.53s. NativeF25 Donev6 efter dessa grindar. F25A1–A3 uppfyllda; E06A3 verifierad men A2 återstår för F26:s kompletta liveflöde. E06 fortsattActive/egen2av3. [Granskning och SHAs](docs/reviews/F-25.md).

### Task F-26 Verifiera TeamPlayer kopplingen på en testepic

**Epic/fas/prioritet:** E-06 / 6 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `1626d7a9-387d-47cd-b20b-86cb2a9f0613`.

**Körbar:** Nej — granskad, integrerad och verifierad. NativeDone efter Task→Epic6d6ebd9 och efterkontroller; trust/retry är bevarad historik.

**Källa:** A §§6, 16, 40; W §§13–18, 25, 39. **Berör:** Kanban-prov, dokumentation, ID-mappning.

**Beroenden:** F-25. **Externa förutsättningar:** X-01 och X-02; särskild testepic med tillåtna statusskrivningar.

**Arbetsinstruktion för Codex:** Kör läsning, bekräftad Worker-start, blockerarrapport och verifierad taskintegration mot testepicen. Prova bortkoppling under en statusskrivning och återställ synk. Dokumentera aktuella projekt/epic/task-ID och återstående blockerare.

**Resultat och kontrakt:** Attention-skrivning, manuellt tillförd provinput och bekräftad fortsättning verifieras här. Bootstrap-operatören använder redan levererad F13-park/resume och lämnar ett beständigt avgränsat inputmeddelande i samma session; automatisk Attention-policy/input-loop kommer i E-08/F43. Testepicen ska särskiljas från projektets produktbacklogg. Runtime och TeamPlayer avstäms utan att Kanban ensam flyttar Git eller runs.

**Acceptans**

- [x] **F-26.A1:** Testtaskens Kanban följer Planned → Active → Attention, manuellt tillförd input och bekräftad fortsättning till Active samt verifierad leverans till Done med rätt underlag.
- [x] **F-26.A2:** Nätfel lämnar synkavsikt som kan slutföras efter återanslutning.
- [x] **F-26.A3:** Ingen annan epic/task ändras och inga credentials hamnar i rapporten.

**Verifiering:** Verkligt MCP-prov med ofarlig testtask, kontrollerad bortkoppling och före/efter-läsning.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Coordinator/start E-06 (2026-10-08):** från ren verifierad main84fb77a3141cae25710554b497b8705f7768cbe8 efter E05 PR#5/main9d16c7f/469pass684.75s och Donev17/descriptionmatch. Ren feature/epic-e06 i eget worktree, NativeE06 InProgress/Activev7. Write/get_me verifierar HerdrCoordinator och Userblitterbot@gmail.com. X02 separat namngiven [TEST]epic8051e9de-f4dc-4277-8f80-62b1c36c4690 skapad Pending med unik idempotencyKeyherdr-coordinator-e06-mcp-probe-20261008 och återläst. Fixtureepic är externa kontraktsprov/testdata, ingen implementations-/produktrun eller förtäckt produkt-Done; alla skapade testtasks får verifiedUser105f26a7-0648-438d-94fd-3260ac3af4ee. Inga andra projekt ändras, IDs/historik bevaras. F23 första kandidat efter X02; lokala credentialvärden har inte skrivits till dokument/logg/prompt.

**Start F26 (2026-10-08):** list_projects/get_me verifierar HerdrCoordinator/Write/User105f26a7 (blitterbot@gmail.com); list_epics/list_tasks visar14epics/54tasks, inga tidigare egna pågående implementationstasks, E06Activev12/egen2av3 och samtliga6native beroendenDone. F25review589631e/slutmergede46d0f/final12tests83.58s/nativeprodukt/Ruff/build PASS, NativeDonev7 med exaktbeskrivning. Task/e06-f26 i separat worktree från ren aktuell epic90d2d3c810d45957e6900ed287324525d54ded45. Native Pendingv1→InProgressv2 och återläst User-tilldelning före kod/runtimearbete. Första bootstrap-preparationskommandot kördes felaktigt utan uv och saknade paketimport; claim fortsatte därför före lyckad worktree-preparation. Avvikelsen rättades direkt med uv/GitAdapter, ren branch/bas verifierades och tasken återlästes innan någon kod/runtime ändrades. Ingen beroendeordning eller ownership ersattes. Färsk isolerad fixture bevarar alla äldre prov; en Worker, inga parallella backloggfeatures.

**Verkligt hinder F26 (2026-10-08):** native Codex visar Folder access/Trust and continue för den nya ofarliga fixturesökvägen `.worktrees/task-e06-f26/.herdr/probes/f26/repo`, skild från tidigare betrodd F10-fixture. Herdr-skillen kräver användarbeslut före svar på faktisk trust-/approval-UI. Fråga skickad asynkront, inget svar har automatiskt valts. Runtime STARTING/runf5b1db25-7a1a-4baa-b69c-dad545c507b1/start4dc1c848/PENDING/RUNTIME_BLOCKED, agenthc-4dc1c8486db84b23a587425a/panew1:p1 på egen serverhc-f26-20261008. Slot1 hålls; inga ACK/session/prompt/kod/merge ännu. NativeF26 NeedsApprovalv4; E06Active. Fixtureepicf74e4cbb/task88460303 är separata test-ID:n; fixturetaskPending, ingen fabricerad Active/Attention. Nästa ansvariga roll testoperatör: efter användarbeslut besvara exakt dialog och avstäm samma start/runtime innan återförsök. Ingen senare beroende feature väljs.

**Bevarat arbetsläge F26 (2026-10-08):** harness [scripts/probes/f26_native.py](scripts/probes/f26_native.py) och [liveprov/återupptagning](docs/teamplayer/F-26-liveprov.md) är förberedda. Ruff och diffkontroll PASS; inga F26-kriterier markeras uppfyllda. Verklig fixtureepic Pendingv2→InProgressv3 via levererad synkservice/op4a9485c3 medan fixturetask fortfarande saknar ACK och ligger Pending. Skrivgräns/journal begränsar produktprovets statusskrivningar till fixtureepic/task-ID. Före/efter-avstämningen redovisar F26-utvecklingstaskens separata workflowändringar i status/version/beskrivning; harnessen får inte skriva den tasken. Övriga boardobjekt och dess övriga fält ska förbli oförändrade. F26 fortfarande Attention/NeedsApproval, E06Active/egen2av3; full livekedja och återanslutning återstår efter beslut.

**Återupptagning F26 (2026-10-09):** användaren godkände uttryckligen trust för samma F26-reporot; NativeF26 NeedsApprovalv6→InProgressv7. get_me/list_projects och board15epics/55tasks verifierar samma User/Write, E06Activev12 och samtliga6beroendenDone. Egen testserver var stoppad sedan föregående körning; omstart av endast hc-f26-20261008 återställde tom shell i samma pane men nytt terminal-IDterm_65d64c10f5d481. Avstämning av samma start avvisades korrekt (RUNTIME_PANE_CHANGED); ingen agent/assignment/ACK/session finns. Gamla databasen/journaler/slot bevaras som misslyckat startförsök, ingen bindning fabriceras och ingen recoveryservice från F47 behandlas som levererad. Testoperatören kör därför ett nytt isolerat SQLite/F05-prov under f26-r2 mot samma oförändrade och godkända Git-reporot, nya lokala run/branch-ID:n och samma externa testepic/task. Originalets boardbaslinje och startjournal bevaras. Ingen senare feature eller samtidig Worker startas; detta ändrar inte produktens start-/recoverykontrakt.

**Verifierat nativeprov F26 (2026-10-09):** [liveprov](docs/teamplayer/F-26-liveprov.md)/[publicproof](docs/teamplayer/F-26-prover.json). Samma externa fixtureepicf74e4cbb/task88460303 och godkända reporot, nytt faktiskt F05-ägarskap efter avbrutet startförsök; run195d1ed1/session01a11ff3-8f54-7b70-893e-8a5a30f2f5e6 bevarad genom BLOCKED→fysisktPARKED→resume och ett enda inputmeddelande. Native taskPending→InProgress→NeedsInput→InProgress→Donev9; epicPending→InProgress→Donev4. Source079b6f25616c81c30b59ba685087d8a821cade40, aktuell fullreview3451bytes/SHA256cf3bd3328bbc43390e863eb4977c2fecfe0503f9dae5f2c88c855f326d0adccb/context36e6093b; oberoende9unittest+Unicode/type/empty på rapport/review/merge/aggregate/main PASS. Faktisk no-ffTaskmerge7197a73b183bd3613968a8fac534c20e8bd56413, posttest och fysiskstop28149470 före slotrelease/Done; replayEXISTING/enmerge/enresume. Faktiskt stängt MCP-transport gav beständig PENDING/WRITE_OUTCOME_UNKNOWN-op2f125089; återanslutning slutförde samma synk, fyra unika historikmarkörer exakt en gång. F08 aggregate/review/exakta parents/fixturmainmerged4215a26ba5e77d64a1fd4aed4117e5313c43563/finaltest PASS före testepicDone. Tio skrivförsök endast fixtureID:n; fullF24 före/efter jämför övriga boarddomänobjekt oförändrade/digest640d0743, separat dokumenterade status/version/textändringar på utvecklingstaskF26. Credentials hålls utanför underlaget. F26A1–A3 och E06A2 verifierade; E06 egen3/3 men fortsattActive inför samlad review/mainintegration. Utvecklings-F26 fortfarandeActive tills faktisk egen review/Task→Epic; ingen produktionsautonomi/recovery/F38claim. Ursprunglig avbruten run/slot/journaler bevaras; ingen låtsad park/Done.

**Utvecklingsverifiering F26 (2026-10-09):** uv run --locked pytest tests/test_startup.py:20PASS9.37s; Ruff/build/configCLI/diff/lokala dokumentlänkar PASS. Public credential-redaction-check mot aktuella privata MCP-header-/bearervärden:3filer PASS, inga värden skrivs ut. Separat /proc-cwd/paneprocess-avstämning visar endast återställd shell i ursprunglig avbruten worktree, ingen orphanCodex. Den kontrollen är även införd före framtida retryförberedelse; originaljournalen ändras inte retroaktivt. Nativeprovets fulla export passerar. För tidigt reviewförsök innan Worker-idle/READY avvisades; därefter färsk rapport/oberoende test och aktuellt context godkända. Inga grindar sänktes.

**Slutleverans F26 (2026-10-09):** source918bb1d8cd91426d02b1129ba8756cd48babe751 mot aktuellEpic90d2d3c810d45957e6900ed287324525d54ded45; full5fildiff64027bytes/SHA256089f656d5045e909f0b89fa9bab74599d70a77bb620f451dd1cda1592609b919. Integration APPROVED och faktisk bootstrapGitAdapter no-ffTask→Epic6d6ebd956b548df40c36e2ae89420c3f47c15965, exakta parents och granskad tree utan adopterade manuella produktruns. På merge20starttestsPASS6.98s samt Ruff/build/configCLI/diff och full nativeexport med faktisk Epicproduktmodul PASS; source20PASS9.37s/links/credentials PASS. F26A1–A3uppfyllda; NativeDonev9 med verifiedUser105. E06Active/egen3av3 inför samlad verifiering/PR/mainintegration. NativeWorker fysiskt inaktiv/agentlista tom och endast egen testserverhc-f26-20261008stoppad; samtliga gamla/newfixtures och historik bevaras. [Slutreview](docs/reviews/F-26.md).

**Coordinator/slutleverans E06 (2026-10-09):** aktuell APPROVED epic1fb14a47a62d42e5af8ba148e3b9318f26b521fd mot main84fb77a3141cae25710554b497b8705f7768cbe8; komplett34fildiff292847bytes/SHA256a335040866f1bb915e4a892dfd396a65a74cd5e44770a2a871c655f4559ae0b3/operation794a18b7-1c7a-4221-9273-39a5da16d5bf. Samlad uv run --locked pytest:588PASS1146.77s; Ruff/build/CLI/diff/exakta wheelmoduler/rollprompter/länkar PASS. PR https://github.com/johanLstang/HerdrCoordinator/pull/6; faktisk bootstrapGitAdapter no-ffMainmerge54e346da7fa2c9ff9eeb3856c8e64907b8bd6901 med exakta parents och identisk granskad tree. På faktisk Mainmerge205relevanta tester380.28s/exit0 för alla ändrade produktgränser/MCP/state/persistens/epicintegration/CLI samt Ruff/build/config/diff/wheel/länkar PASS; full588grind låg på identisk granskad tree före merge. Ordinarie push/remoteMain och PRmerged/closed/exaktmergeSHA återlästa. Alla4tasksNativeDone/verifiedUser105; egenacceptans3/3. NativeE06Donev14 återläst efter fulla leveransgrindar. Läs-/ägarskaps-/roll-/statusbevis, beständig outbox/CAS/readback/exakt-en-gång-historik samt native same-sessioninput/park/resume/task/epic-main/liveclosedtransport verifierade. Schema2/oförändrade beroendeversioner; långlivade loopar och F38OS-autonomigate är senare arbete. NativeWorkers inaktiva/egenF26testserverstoppad; avbruten originalstart/slot/journaler och lyckat prov bevaras utan fabricerad recovery. [Slutreview](docs/reviews/E-06.md). Nästa genomförbara feature F27 i E07 från verifierad aktuellmain.

## Epic E-07 Genomför beroendestyrda tasks med två Workers

**Fas:** 7. **Prioritet:** P1. **Kanban-status:** Done. **TeamPlayer Epic-ID:** `75285fe5-e9bb-46ea-b5fd-19135c40166d`.

**Körbar:** Nej — slutgranskad, mergad till main via PR #7 och slutverifierad Done. **Beroende:** E-06 Done på main.

**Källa:** A §§17–18, 29–30, 41, 48; W §§8–10, 23, 27–28.

### Resultat och omfattning

En epic kan genomföra minst tre tasks med högst två aktiva Workers utan manuell tilldelning och utan att beroenden startar för tidigt.

**Ingår:** Körbarhetsbedömning, slotreservation, scheduling, serialiserad integration och prov med tre tasks. **Utanför:** Flera samtidiga epics, fler än två Workers och dynamisk scaling.

**Gemensamma regler:** tillämpa samtliga sex kontrakt ovan och de ingående taskernas förvillkor. **Risk och beslutspunkt:** Kanban Active omfattar även review och får inte ensam användas som sloträknare. D-03 och F-28 definierar beständiga reservationer; F-29 serialiserar merge mot epicen.

### Tasks och beroenden

| Task | Leverans | Taskberoenden utöver epicens beroende | Prioritet |
| --- | --- | --- | --- |
| F-27 | Välj endast körbara tasks i rätt beroendeordning | E-06 | P0 |
| F-28 | Reservera högst två aktiva Worker slots | F-27 | P0 |
| F-29 | Driv scheduling och serialisera taskintegration | F-28 | P1 |
| F-30 | Verifiera tre tasks med två parallella Workers | F-29 | P1 |

### Epicacceptans

- [x] **E-07.A1:** Två oberoende tasks kan arbeta samtidigt och tredje task startar när en säker slot är ledig.
- [x] **E-07.A2:** Ett taskberoende blir körbart först efter granskad merge och godkända integrationskontroller.
- [x] **E-07.A3:** Samtidiga starter och integrationsförsök bryter inte workergräns eller review mot aktuell epic.

Epicen följer dessutom den gemensamma definitionen av Done. Acceptansen verifieras genom taskernas underlag och ett samlat prov av epicens resultat.

**Leveransläge (2026-10-09):** E07 Done efter PR #7, mainmerge `9ff5eb8698f2a0750d5eea3309a6ccb2d3c7aadd` och 119 sluttester PASS. Alla fyra tasks är Done med aktuella reviews och faktiska taskmerges. Egen acceptans 3/3; samlad verifiering täcker samtliga 692 aktuella testfall. [Epicens slutreview](docs/reviews/E-07.md).

### Task F-27 Välj endast körbara tasks i rätt beroendeordning

**Epic/fas/prioritet:** E-07 / 7 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `8c9e5322-28c7-4310-b444-4c3a843fb671`.

**Körbar:** Nej — granskad, integrerad och verifierad Done på E07.

**Källa:** A §§17–18, 41; W §§9, 27–28. **Berör:** Scheduler, beroendegraf, Git/runtimeunderlag.

**Beroenden:** E-06. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera task_get_next och beräkning av körbarhet från status, krav, externa förutsättningar, prioritet och beroenden. Använd stabil ordning vid lika prioritet och förklara varför varje task inte kan startas.

**Start/precisering F27 (2026-10-09):** E06 Done/main54e346d, mainbas ec28744 och native User105-tilldelning/beroenden verifierade. Coordinator startar E07 Active; Integration plockar F27 Active. Bootstrap GitAdapter skapade feature/epic-e07 och task/e07-f27 i separata worktrees från ec28744, utan fabricerade produkt-runs. Worker implementerar endast F27. task_get_next är läsande: betrodd operatör registrerar UUID→LocalBoardBinding, fullständiga LocalTaskSpec, stabil lokal taskordning och föregående epicberoenden. Boardtext blir aldrig en exekverbar specifikation. Samma-epic-beroenden kräver faktisk F21-delivery, registrerad aktuell approval/review, no-ff-merge, godkänt integrationstest och säkert stopp; tidigare epics kräver dessutom F08-mainmerge/sluttest och egen acceptans. Saknad explicit koppling/proof ger blockerare. Urval reserverar/startar inte, och start måste återvalidera aktuella förvillkor (F28/F29).

**Resultat och kontrakt:** Planned och komplett specifikation krävs. Föregående task ska vara granskad, integrerad och verifierad; Kanban Done ensam räcker inte om Gitunderlag saknas. Beroenden till tidigare epics kräver main-merge. Cykler, okända ID:n och Attention gör relevant kandidat ej körbar.

**Acceptans**

- [x] **F-27.A1:** Två oberoende Planned-tasks kan väljas medan en beroende task väntar.
- [x] **F-27.A2:** READY_FOR_REVIEW eller APPROVED hos beroendet öppnar inte nästa task; verifierad Done gör det.
- [x] **F-27.A3:** Cykel, okänt beroende och saknat mergeunderlag ger konkreta blockerare och ingen start.

**Verifiering:** Kända beroendegrafer med oberoende tasks, cykler och avvikande Kanban/Gitdata.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Worker-underlag F27 (2026-10-09):** TaskSelectionService och läsande MCP task_get_next levererade i task/e07-f27. Fullständiga operatorregistrerade specs/bindings/ordning; grafens hela beroendekedja, native User/Pending, unika taskägare och upptagna Gitresurser kontrolleras. F21/F20/F18/Git/test/stopp/Done-event och tidigare epicers F08/egen acceptans/main/sluttest återläses utan mutation. 51 specifika tester PASS137.50s;44 MCP/startup/CLI-regressioner PASS14.21s. Ruff/build/config/diff/exakta wheelmoduler/rollprompter/länkar PASS. Verkliga temporära Git/SQLite/F21/F08 och SDK-MCP; board/runtime/processobserver simulerade, ingen native parallellitet eller säkrad autonomi påstås. Två felaktigt konstruerade negativa testfixtures rättades (scopebunden Coordinator och tidigare registrerad epicbas), utan svagare produktgrindar. [Kontrakt och verifiering](docs/scheduling/F-27-korbarhet.md). READY_FOR_REVIEW; kriterier/status Done kräver faktisk Integration-review/merge och tester på epic.

**Integration/slutleverans F27 (2026-10-09):** Full8filsreview a815f1b929fc5fbd378c8cf75ec37ce6fe8ed7a2 mot ec28744f358a818913746560f83e9429caa2517c;58834bytes/SHA256d8ab9bc17817287ecce9f9128b637c91a161860fa9067d2474aff2163d1f7ed2 APPROVED. Faktisk bootstrapGitAdapter no-ffTask→Epic161d3f5ba98b1ae12717f549a98f69f6d6e51dfd/operation9bfa6777-b3ec-44bd-8fdb-a7f2ecf27753/exakta parents/identisktreviewtree. På faktiskmerge172relevanta tester145.70s/exit0 och Ruff/build/config/diff/exaktawheelmoduler/rollprompter/länkar PASS. Source/epic ordinariepush och remoteSHA återlästa. NativeF27Donev5 återläst, User105; acceptans3/3. E07Active/egen0av3, kvar F28–F30 och samlad/native epicverifiering/mainintegration. [Sparad review](docs/reviews/F-27.md). Nästa prioriterade task F28; inget ändrat leveransberoende.

### Task F-28 Reservera högst två aktiva Worker slots

**Epic/fas/prioritet:** E-07 / 7 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `3f47197b-324f-4b02-87a7-759fc22620ce`.

**Körbar:** Nej — återöppnad CLI-korrigering är granskad, integrerad och verifierad Done i E07.

**Källa:** A §§17, 29–30, 41; W §§8, 10, 18, 26. **Berör:** Scheduler, slotpersistens, taskclaim.

**Beroenden:** F-27. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Utöka Worker-start från en till två slots med atomisk reservation och unikt ägarskap per run. Implementera claim/release enligt D-03 och verifiera race mellan ny start och återupptagning. Behåll stöd för workergräns ett i testläge.

**Start/precisering F28 (2026-10-09):** User105/Write, F27Donev6/E07merge161d3f5/172tester och E06Done på main verifierade. Integration plockar F28; task/e07-f28 från aktuellE07f9ec93d, utan adopterade produkt-runs. En gemensam intern slotpolicy används av ny taskclaim, runtime-start och samma-session-resume i SQLite-transaktioner. Settings.max_workers=1 eller2 respekteras; befintliga slotreservationer är beständiga i TaskRun och taskägaren unik enligt befintligt schema2. CLAIMED/STARTING/review/fix och okända sidoeffekter behåller kapacitet. Ett misslyckat försök före någon runtime-startavsikt/bindning kan frigöra reservation när tjänsten verifierat att ingen Worker ens kunde startas; samma task/run/operation återanvänds vid säkert retry. Efter runtime-startavsikt krävs F13:s faktiska stopp/inaktivitetsbevis före release. Parked/Done utan sådant bevis eller motstridiga reservationer spärrar ny kapacitet. Ingen agent får välja slot eller skicka ett inaktivitetsboolean. Native parallellitet provas i F30; F28 använder kontrollerad runtime och riktiga samtidiga Git/SQLite-serviceanrop.

**Resultat och kontrakt:** CLAIMED och STARTING reserverar kapacitet. Reservationen hålls genom arbete och review/fix till bekräftad parkering eller avslut; parkerad session räknas inte. Ledig kapacitet beräknas från egna reservationer och bekräftad runtime, inte bara WORKING eller Kanban Active.

**Acceptans**

- [x] **F-28.A1:** Tre samtidiga startförsök ger högst två reserverade aktiva Workers.
- [x] **F-28.A2:** Samma task kan inte äga två slots eller startas av två schedulervarv.
- [x] **F-28.A3:** Startfel och bekräftat sessionsavslut frigör rätt reservation; osäkert stopp frigör den inte.

**Verifiering:** Samtidiga serviceanrop mot temporär SQLite och kontrollerad runtime med långsam start och okänt stopp.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Worker-underlag F28 (2026-10-09):** Gemensam intern WorkerSlots-policy för F15/F11/F13, atomisk reservation i schema 2, max_workers 1–2 och unik run. Säker pre-runtime-release återanvänder samma run/intent/bas; efter startintent krävs F13:s faktiska stoppbevis. Motstridiga claims, felaktiga bindings, otillräckligt stopp och sänkt kapacitetsgräns spärrar ny start. På slutlig källa: `uv run --locked pytest tests/test_worker_slots.py tests/test_task_start.py tests/test_runtime_start.py tests/test_runtime_lifecycle.py tests/test_task_merge_service.py tests/test_task_selection.py tests/test_teamplayer_sync.py tests/test_mcp.py -x` — 227 PASS, 617.63 s, exit 0. De 19 slotproven använder konkurrerande serviceanslutningar, verklig temporär Git/SQLite och kontrollerad runtime/processobserver. Ruff/build/config CLI/diff, 51 exakta wheelmoduler, två rollpolicies och 100 dokumentlänkar PASS. Två felaktiga testantaganden om startordning respektive ändrad retry-timeout rättades utan svagare produktgrindar. Ingen native parallellitet eller full autonom sandbox påstås; F30/F38 återstår. [Kontrakt](docs/scheduling/F-28-slots.md). READY_FOR_REVIEW; Done kräver faktisk Integration-review, merge och eftertest.

**Integration/slutleverans F28 (2026-10-09):** Full 12-filsreview cb4fd0dca7294879b5e0d1db399eb2ada31aeb37 mot f9ec93d4ec9a119dac8d3029aa80d61e8489fddd, 60203 bytes/SHA256 ce45b18b84d348ebb2764fe2225c54c4cd8fdf683f16b85ca303ab34e30cfdfe, APPROVED. Faktisk bootstrap-GitAdapter no-ff Task→Epic ba47a8a4bc465f51a57fb258ff3faef29a6f1340, operation 435f4dae-bea7-4f36-9725-f731a2842717, exakta parents och identiskt reviewtree. På faktisk merge: 98 slot/lifecycle/taskmerge/persistens/state-tester PASS, 183.04 s, exit 0; Ruff/build/config/diff/exakta wheelmoduler/rollpolicies/101 länkar PASS. Source och epic pushade, remote-SHA samt oförändrad main ec28744 återlästa. Native F28 Done v4/User105 verifierat; egen acceptans 3/3. E07 kvar Active, egen acceptans 0/3; F29–F30 och samlat native prov/mainintegration återstår. [Sparad review](docs/reviews/F-28.md). Nästa prioriterade task F29; ingen ändrad leveransordning.

**Coordinator-korrigeringsbeslut F28 (2026-10-09):** Samlad E07-grind på produktkod f267306/metadata17b2cfd gav 356 PASS och ett fel i äldre F15 CLI-test: hårdkodad förväntan max_workers=1 medan faktisk grundkonfiguration är2. Detta strider mot redan beslutat F28-kontrakt1–2, inte mot taskens krav. F28 återöppnas Active nativev6, User105, för enbart testkorrigering med explicit max_workers1 respektive2 och bibehållen kontroll av scope/ingen implicit runtime. Ingen produktkod, schema eller policy ska ändras. Integration synkade aktuell17b2cfd till ursprunglig task/e07-f28 med bootstrapGitAdapter no-ff3b4d6ba6448deb87922e0ddb01223f5b2e8e8c6c,operation586b853b-e056-4291-b3da-8c369498fb02; exakta parents/branches/paths/clean och treeidentitet verifierade. Tidigare F28/F30-reviews, merge-SHA och nativeprov bevaras. Worker implementerar/testar/committar här; ny faktisk review/Task→Epic/eftertest krävs före F28 Done igen. E07 förblir Active; PR7draft och mainintegration väntar. Slutför detta före nästa feature, utan ändrad backloggordning.

**Worker-korrigering F28 (2026-10-09):** CLI-kontraktsprovet använder nu explicit operatörskonfiguration max_workers=1 respektive2 och verifierar båda, samma Integration-principal och inga implicit startade runs. `uv run --locked pytest tests/test_task_start_cli.py tests/test_worker_slots.py -x` — 23 PASS/20.04s/exit0; Ruff/diffcheck PASS. Endast detta test och leveransmetadata ändrades. Worker lämnar READY_FOR_REVIEW på task/e07-f28 från faktiskt synkad aktuell E07; ny Integration-review/merge/eftertest återstår före Done.

**Integration/korrigering F28 (2026-10-09):** Ny full tvåfilsreview source7a08f250c81a291f363ad9cff330c24dcd655174 mot17b2cfda30f7110fbc30ae3b0c46b10338f4f908,9301bytes/SHA256e09e88b448146d53b16c400ce8ace8d7b3618c6f70364ad829a48db4db9665cc APPROVED. Faktisk bootstrapGitAdapter no-ffTask→Epic9ab9252a507b4015091f5b4db955cf4b87470af0,operationa648c0a7-9834-45e0-9d57-a288edcb32d6; exakta parents/identisk reviewtree. På faktisk merge: `uv run --locked pytest tests/test_task_start_cli.py tests/test_mcp.py -x` — 15 PASS/5.37s/exit0; source CLI/slots23PASS20.04s; Ruff/diff PASS. NativeF28Donev9/User105 återläst; tidigare acceptans/nativebevis oförändrade. [Kompletterad review](docs/reviews/F-28.md). E07 Active och samlad regression fortsätter med resterande210tester; tidigare356PASS/122PASS återanvänds bara för exakt oförändrade produkt-/testfiler. Ingen mainmerge förrän komplett grind och aktuell slutreview.

### Task F-29 Driv scheduling och serialisera taskintegration

**Epic/fas/prioritet:** E-07 / 7 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `56b76e54-d870-452a-a477-4d4d4177260f`.

**Körbar:** Nej — verifierad och integrerad i E07; tasken är Done.

**Källa:** A §§17–18, 21, 29, 41; W §§23–28. **Berör:** Schedulerloop, mergekö, status/events.

**Beroenden:** F-28. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera deterministisk service-loop för start, observation, reviewkö och påfyllnad efter avslut. Serialisera merge per epic och verifiera tasken mot den epicversion som gäller vid integration. Pausa berört arbete vid fel utan att starta samma task på nytt.

**Start/precisering F29 (2026-10-09):** User105/Write och samtliga native beroenden Done verifierade; F28 Done v5 efter granskad E07-merge ba47a8a/98 eftertester, E06 Done på main. Integration plockar F29; separat task/e07-f29 från aktuell E07 c4d789e genom bootstrap-GitAdapter utan adopterade produkt-runs. En begränsad async service-tick observerar egna registrerade runs, driver start/rapport/review/leverans/statussynk och fyller säkra lediga slots från nytt F27-urval. Ingen långlivad agent eller implicit autonom drift införs före E09/F38. Betrodd operatörskomposition registrerar fullständiga specs, native UUID-bindings, tidigare epicbevis, runtime och reviewkonfiguration. Claim återvaliderar full körbarhet inom samma Gitlås/SQLite-transaktion som F15:s beständiga ägarskap/slot; claimbevis sparas före Git/runtime. Ny boardläsning och F25:s autentiserade bindning/CAS-synk kontrollerar tilldelning/kontrakt före fortsatt start. Ingen atomisk transaktion över TeamPlayer/Git/SQLite påstås. Projektets schedulerlås serialiserar ticks och F21:s befintliga lås/deliveryintent serialiserar faktisk integration även mot andra serviceanrop. Stabil journal per task/handoff/context återanvänder kända sidoeffekter efter upprepade events/omstart. Review sker seriellt mot aktuell epic, aldrig automatiskt godkänt av scheduler: befintliga reviewverktyg eller en betrodd operatörsfunktion lämnar versionsbundet beslut. Enbart ändrad epicbas kan ogiltigförklara befintlig approval och återköa samma oförändrade verifierade task genom en intern, faktakontrollerad övergång APPROVED→READY_FOR_REVIEW; historiken och slot/session bevaras, ny full review/test krävs. Ändrad taskkod, konflikt, okänt test/start/stopp och andra fel pausar berört pipeline-steg med beständig orsak; ingen ersättningsrun, blind omstart eller nytt testförsök gissas. TeamPlayer-synkfel återförsöker enbart synk när lokal leverans redan är verifierad. Manuell utvecklingsbootstrap adopteras inte; kontrollerade Worker-scenarier med riktig Git/SQLite/MCP provas här, native tre-taskprov i F30.

**Kontrakt för parallella rapporter F29 (2026-10-09):** Det verkliga två-Worker-serviceprovet visade F16:s tidigare en-Worker-begränsning: B:s native slutcommit saknar A:s senare epicmerge och kan därför inte ge ett aktuellt reviewunderlag före F18:s synk. Worker-rapport/test använder nu en separat läsande källsnapshot mot F05:s verifierade taskbas eller senaste faktiska F07-synks source/epiccommit. Exakta branch/path/source/base, ren Git, original native rapportproveniens och testsresultat krävs fortfarande. Verifieringsjournalen märks purpose=worker_report/source_base_commit och saknar aktuellt review-target; den kan inte användas för approval eller leverans. F18 synkar därefter till aktuell epic och kör nytt test på exakt aktuellt task/epic-par före F20/F21. Ingen native rapportcommit skrivs om eller fabriceras. F25:s dependencybindning läser unika registrerade runs inom samma projekt även för tidigare epics; F27:s faktiska main-/acceptansbevis krävs före sådan claim. Scheduler äger en beständig Integration-principal per produkt-epic, förhöjer ingen roll och kräver tidigare Coordinator-bindning/start. MCP task_schedule aktiveras endast genom explicit betrodd Python-komposition och tar bara project/epicrun, inte specs, beslut, roller, slots eller återförsöksbooleans. Om en synk återstår efter verklig leverans återförsöks enbart F25-synken; Git/runtime/test upprepas inte.

**Worker-underlag F29 (2026-10-09):** Beständig begränsad TaskSchedulerService och operatörsaktiverat MCP task_schedule levererade. Full F27-graf återvalideras i F15-claimtransaktionen före Git/runtime; F25-bindning/CAS och färska boardläsningar före start. Projektlås och F21 serialiserar aktuell review/merge; ingen rollförhöjning, automatisk approval eller bootstrapadoption. Worker-källtest skiljs från aktuellt reviewpar för parallella rapporter. Stabila task/handoff/context/deliveryjournaler, pause med konkret orsak och enbart synk-retry efter lokal Done. Slutlig källa: `uv run --locked pytest tests/test_task_scheduler.py tests/test_states.py tests/test_task_start.py tests/test_git_integration.py tests/test_worker_report_service.py tests/test_task_review_service.py tests/test_task_changes_service.py tests/test_task_approval_service.py tests/test_task_merge_service.py tests/test_task_selection.py tests/test_teamplayer_sync.py tests/test_mcp.py -x` — 323 PASS, 918.98 s, exit 0. Nio schedulerprov visar A/B, C efter A, aktuell B-review, repeat/reopen/lås/identitet, riktig SDK-MCP, ägarrace, äldre approval, ändrad taskkod, testfel, osäkert stopp och förlorat synksvar; verklig Git/SQLite/testprocesser med kontrollerade board/runtime/process-/beslutsadaptrar. Ruff/build/config/diff, 52 exakta wheelmoduler, två rollpolicies och 119 lokala länkar PASS. F27:s befintliga låsta grafkropp har identisk AST efter refaktorering. Native parallellitet och autonom miljögate återstår i F30/F38. [Drift och kontrakt](docs/scheduling/F-29-scheduler.md). READY_FOR_REVIEW; Done kräver faktisk Integration-review/merge och eftertest.

**Resultat och kontrakt:** Loopen är servicebaserad i fas 7; den långlivade Integration Agent tar besluten via verktygen i E-09. Två arbetande tasks kan producera resultat samtidigt men endast en leveransmerge åt gången. Ändrad epic ogiltigförklarar ett äldre godkännande.

**Acceptans**

- [x] **F-29.A1:** När task A avslutas startar nästa körbara task i frigjord slot utan manuell tilldelning.
- [x] **F-29.A2:** Två samtidiga taskresultat integreras seriellt och task B verifieras mot epic efter A.
- [x] **F-29.A3:** Ett upprepat eventsvar eller schedulervarv ger ingen dubbel Worker, review eller merge.

**Verifiering:** Serviceintegration med två kontrollerade Workers, samtidigt färdigställande och förändrad epiccommit.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Integration/slutleverans F29 (2026-10-09):** Full 19-filsreview 6b59c3a01017a84bf15d1dd01189b89401836675 mot c4d789ee5a0319eb3a3fc79dccd15ad7641e45e0, 129575 bytes/SHA256 4108449f73fae3a3c0bea0b1c4610f7c926aaab2249aabe6415585c1d1340bc0, APPROVED. Faktisk bootstrap-GitAdapter no-ff Task→Epic 66f381e4c4654701e5c755e580c9fe6ddfb367ed, operation 3a8a348f-23cc-4639-a91a-c317767c8f96, exakta parents och identisk granskad tree. På faktisk merge: 103 scheduler/state/approval/taskmerge/slot-tester PASS, 339.71 s, exit 0; Ruff/build/config/diff/52 exakta wheelmoduler/två rollpolicies/120 länkar PASS. Source och epic pushade och remote-SHA återlästa; main ec28744 oförändrad. Native F29 Done v5/User105 återläst; taskacceptans 3/3. E07 kvar Active, egen acceptans 0/3 inför F30:s native prov och samlad slutreview/mainintegration. [Sparad review](docs/reviews/F-29.md). Nästa prioriterade task F30; ingen ändrad ordning.

### Task F-30 Verifiera tre tasks med två parallella Workers

**Epic/fas/prioritet:** E-07 / 7 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `5618ec4b-f817-4789-b45c-284e29199936`.

**Körbar:** Nej — granskad, integrerad och verifierad Done i E07.

**Källa:** A §§41, 48; W §§8–10, 23–28. **Berör:** Integrationsscenario, driftinstruktion.

**Beroenden:** F-29. **Externa förutsättningar:** X-01 och X-02; testepic med tre små och oberoende verifierbara tasks.

**Arbetsinstruktion för Codex:** Bygg en liten testepic med A och B oberoende samt C beroende av integrerad A. Kör serviceflödet med två Workers, review och taskmerge. Samla tidslinje, slotreservationer, commits och Kanbanförändringar.

**Start/avgränsning F30 (2026-10-09):** Integration verifierade User105/Write, F29 Done v6 efter granskad E07-merge 66f381e/103 eftertester och samtliga native beroenden Done; E06 finns verifierad på main. task/e07-f30 från aktuell E07 6c711d5 genom bootstrap-GitAdapter, inga produkt-runs adopterade. Separata F30-native test-ID:n, egen databas/provjournal och uttryckligt namngiven Herdr-server. Återanvänd den tidigare faktiskt godkända ofarliga F26-reporoten; bevara dess main, gamla branches/worktrees/provjournaler och skapa nya faktiskt F05-ägda F30-resurser utan adoption. En registrerad test-Coordinator förbereder nya epicens AGENTS/README-regler före taskstart så gamla F26-prefixinstruktioner inte gäller F30. A/B är oberoende små funktioner, C använder granskad/integrerad A. F29:s tick väljer/startar/levererar/synkar tasks; operatören ger aktuella faktiska reviews, ingen manuell scheduling eller implicit approval. Samla SQLite-events, operationer, exakta source/target/review/merge/test/stoppbevis, native session/process/worktree samt överlappande working-observationer och skyddad full boardbaslinje. Kontrollera högst två reservationer vid varje domänövergång och observerad native snapshot, samt A-Done/merge/test före C-claim. Fixture-epicen förblir Active efter task-Done eftersom detta prov inte omfattar dess mainintegration/E10. F38:s autonomi-/miljögate kvarstår. Native fixture-skrivningar sker i separat provoperatörsroll efter granskad harness, aldrig som utvecklingens Worker-roll.

**Avstämning/precisering F30 (2026-10-09):** Första lokala F05-förberedelsen skapade faktiskt ägd PLANNED epic och seed cb1d80f2739d8b8c89391dbdeed91d76d056db48 ovanpå oförändrad tidigare fixturemain d4215a26. Harness använde fel metadata-API för current_commit; strikt StateStore avvisade uppdateringen och ingen native task/Worker eller TeamPlayer-fixture hade ännu skapats. Bevara samma Git/DB och avsluta endast känd saknad checkpoint efter ägar-/branch/path/bas/parent/full-diff-kontroll; kör inte prepare eller commit igen. Samma API-användning i F29:s interna approval-requeue rättas inom F30:s verifieringsscope: verifierade commitfält går via update_run_metadata, runtimefält via update_runtime_metadata. Ett konkret serviceprov med ändrad faktisk epic-HEAD före metadataavstämning ska kräva ny review och behålla samma task/session/slot; detta ändrar inga acceptanskriterier och ger ingen ny runtime- eller mergebehörighet.

**Native första försök/nytt avgränsat prov (2026-10-09):** Första försöket `.herdr/probes/f30` är underkänt och bevaras. A:s native Codex-start tog emot assignmenttransport medan en uppdateringsdialog var aktiv, körde updater och avslutades före verifierad ACK/session; F29 pausade säkert utan omstart. B implementerade men ACK-deadline löpte ut under operatörens felsökning; ingen taskmerge eller Done registrerades. B stoppades och parkerades faktiskt genom F13; A:s gamla reservation behålls konservativt, utan fabricerad stopprecovery. Efter kontroll av egna agents/processer stoppas endast den egna första testservern. Ett nytt sekventiellt F05-prov med egen `.herdr/probes/f30-r2`, nya lokala project/epic/run/branch/worktree-ID:n och ny namngiven server använder samma godkända reporot och samma tre externa fixture-ID:n som fortfarande är Pending. Ingen extern rollback, ersättning av task-ID eller adoption av gamla runs. Native startup-preflight granskar synlig UI och avfärdar bara kända frivilliga banners; erbjudande om update/trust/approval får inte besvaras av assignmenttransport. Scheduler drive fortsätter observera ACK inom ursprunglig deadline även om en annan task pausas. F47-recovery införs inte här. Det nya provet måste fortfarande själv styrka samtliga F30-kriterier; det gamla får aldrig räknas som lyckad parallellitet.

**Resultat och kontrakt:** Minst två Worker-intervall ska överlappa så att provet visar verklig parallellitet. C får starta först efter A:s granskade integration och verifiering. Epic-slutreview och main-merge tillkommer i E-10.

**Acceptans**

- [x] **F-30.A1:** A och B arbetar samtidigt i olika worktrees och C tar ledig slot efter godkänd A-integration.
- [x] **F-30.A2:** Alla tre tasks blir Done med rätt commits och testunderlag utan manuell scheduling.
- [x] **F-30.A3:** Ingen tidpunkt visar fler än två aktiva/reserverade Workers eller merge mot stale approval.

**Verifiering:** Verkligt Herdr/Codex- och TeamPlayer-prov samt maskinellt kontrollerad tidslinje från events.

**Verifierat nativeprov F30 (2026-10-09):** [drift/prov](docs/scheduling/F-30-nativeprov.md)/[publicproof](docs/scheduling/F-30-prover.json). Verklig Herdr0.9.3/protokoll22, Codex0.162.0, Git/SQLite/TeamPlayer: 15 bracketade A/B-working-overlap, olika worktrees/sessioner/processer, 28 domänövergångar med högst två reservationer. F29 väljer/startar alla tre; C:s slot1/claim efter faktisk granskad A-Done/merge637bd2e/test/stop. Fyra explicit faktiskt granskade approvals; gammal B-approval mot seed a3d0aaff återköad efter A-merge, ny full review och samma B-session/slot innan merge78e2815. C efter aktuell review mergad6308fb6. Oberoende tester på source/aktuell target/merge och F13-fysisk stop före varje Done; native tasks Done v10/v11/v8, User105; separat fixtureepic840d61d5 Activev5, dess mainintegration ingår inte. Fixturmain d4215a26 och gamla refs/worktrees oförändrade; full F24-baslinje för övriga boardobjekt exakt oförändrad vid export. Extra scheduler-tick skapade inga runtime/assignment/merge/leveranstest/stopp och behöll runs/sessioner/commits; egna testservrar stoppade efter faktisk inaktivitet, journaler bevarade. Första underkända försöket bevaras och ingår inte i lyckad acceptans. Metadataregression34PASS/86.84s, F29-staleapprovaltest1PASS/24.53s, timeline/startup18PASS/0.85s. F30.A1–A3 faktiskt verifierade; utvecklings-F30 fortsatt Active inför egen full review/Task→Epic/integrationskontroller. F38 och F47 framställs inte som levererade.

**Slutlig källverifiering F30 (2026-10-09):** `uv run --locked pytest tests/test_task_approval_service.py tests/test_task_scheduler.py tests/test_f30_timeline.py -x` — 49 PASS/197.13s/exit0. Ruff, build, config-CLI och diffcheck PASS; 52 Pythonmoduler och två rollpolicies i wheel exakt mot källan, 106 berörda lokala länkar PASS. Publicproof kontrollerad mot faktiska Git-parents, approval-source/target, post-mergetest och stopp. Worker lämnar READY_FOR_REVIEW från task/e07-f30; task-Done kräver fortfarande Integration-review/Task→Epic/eftertester.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Integration/slutleverans F30 (2026-10-09):** Full åttafilsreview source1ad07aa39965ccc61c672348eb956f2c51d699da mot aktuellE07 6c711d5a43cc7c80506cb81593b601ec0ec6b31c,135906bytes/SHA2568e554cea962be09f78024931a94808ab4f37ef50755ae0e0629f9198dc592413 APPROVED. Faktisk bootstrap-GitAdapter no-ff Task→Epic f26730670cd36647e8ed62bcd7754011b474b77c,operation9da3c5db-e0c2-4d21-9790-c74e7e32a7a8; exakta parents och identisk granskad tree. På faktisk merge: `uv run --locked pytest tests/test_task_scheduler.py tests/test_states.py tests/test_task_approval_service.py tests/test_task_merge_service.py tests/test_worker_slots.py tests/test_f30_timeline.py -x` — 122 PASS/348.57s/exit0. Ruff/build/config/diff/exakta52wheelmoduler/tvårollpolicies/106länkar PASS; publicfiler kontrollerade mot aktuella privata header-/bearervärden utan läckage. F30.A1–A3 uppfyllda; native utvecklingstask Donev8/User105 återläst. E07 egen acceptans3/3 från nativeprov och samtidighets-/aktuell-reviewgrindar, fortsattActive inför samlad slutreview/PR/mainintegration. Manuella bootstrapworktrees integreras efter faktisk review/path/branch/bas/SHA-kontroll utan adopterade produkt-runs. [Sparad review](docs/reviews/F-30.md). Nästa steg är samlad E07-leverans; F31 startas först efter verifierad E07-Done på main.

**Coordinator/slutleverans E07 (2026-10-09):** Slutreview APPROVED för epic `9a4e8b15e2261339fa47c2512b4b78e1f15419ed` mot main `ec28744f358a818913746560f83e9429caa2517c`: komplett 39-filsdiff, 382454 bytes, SHA256 `eabf913d82f6ba30e893a9851cb6d08590547de7759f96187a9bfe46cd417dea`. Samlad verifiering: 692/692 unika aktuella testfall PASS i disjunkta delmängder 122+356+4+210; tidigare passerade produkt-/testfiler har identiska Gitblobbar. Ett äldre CLI-test stoppade först grinden och rättades genom dokumenterad F28-återöppning, ny full review och faktisk integration; det underkända kommandot framställs inte som PASS. PR https://github.com/johanLstang/HerdrCoordinator/pull/7 är återläst MERGED med exakt mainmerge `9ff5eb8698f2a0750d5eea3309a6ccb2d3c7aadd`, operation `379552d3-fcd2-489e-b94d-cf2f3f847993`, exakta parents och identisk godkänd tree. På faktisk mainmerge: 119 tester PASS/141.54s/exit0 samt Ruff/build/configCLI/diff, 52 exakta wheelmoduler, två rollpolicies och 120 berörda länkar PASS. Remote-main återläst. F27–F30 native Done/User105; E07 egen acceptans 3/3, native Donev14 återläst efter alla grindar. Bootstrap GitAdapter-undantaget användes efter faktiska path/branch/bas/clean/SHA/reviewkontroller, utan fabricerade produktruns eller ägarskap. Native prov visar två Workers, C efter A:s verifierade leverans, aktuell B-review och replay utan dubblering. Schema2/uv.lock oförändrade; långlivade loopar, F38-autonomigate och F47-recovery återstår. Gamla och nya provresurser bevaras. [Sparad slutreview](docs/reviews/E-07.md). Nästa genomförbara feature är F31 i E08 från verifierad aktuell main.

## Epic E-08 Parkera blockerade tasks och återuppta samma arbete

**Fas:** 8. **Prioritet:** P1. **Kanban-status:** Done. **TeamPlayer Epic-ID:** `dc637987-8dce-49ef-a178-7ed819ce6db7`.

**Körbar:** Levererad — PR #8/main9f9b9c6 och slutverifiering genomförda; TeamPlayer Donev11 återläst. **Beroende:** E-07 Done på main.

**Källa:** A §§23, 42; W §§16–18, 22, 38–39.

### Resultat och omfattning

En blockerad task syns i Attention, frigör kapacitet och fortsätter i samma session när nödvändig input och en slot finns.

**Ingår:** Blockerarrapport, verklig parkering, sparad input, väntan på slot och återupptagning. **Utanför:** Automatiskt gissade svar, ersättning av saknat worktree och osynligt skapande av ny task/session.

**Gemensamma regler:** tillämpa samtliga sex kontrakt ovan och de ingående taskernas förvillkor. **Risk och beslutspunkt:** Parkering måste stoppa aktivitet innan sloten frigörs. Saknat bekräftat parkstöd från F-10/F-13 blockerar liveacceptans.

### Tasks och beroenden

| Task | Leverans | Taskberoenden utöver epicens beroende | Prioritet |
| --- | --- | --- | --- |
| F-31 | Registrera blockerare och parkera Worker säkert | E-07 | P0 |
| F-32 | Återuppta Attention med sparat beslut och ledig slot | F-31 | P0 |
| F-33 | Verifiera att Attention inte stoppar andra tasks | F-32 | P1 |

### Epicacceptans

- [x] **E-08.A1:** Blockerarrapport med konkret orsak och inputbehov ger Attention och bekräftat parkerad session.
- [x] **E-08.A2:** En annan körbar task använder frigjord slot medan den första väntar.
- [x] **E-08.A3:** Samma Worker återupptas med sparat beslut utan att workergränsen överskrids.

Epicen följer dessutom den gemensamma definitionen av Done. Acceptansen verifieras genom taskernas underlag och ett samlat prov av epicens resultat.

**Slutleverans E08 (2026-10-09):** Coordinator APPROVED epic `4a6ad3f2e1539b21a51764c78a43eacd39699c64` mot main `4a4ebe114c2289911c446bd783a1c000805973c2`;33 filer/570774bytes/SHA256 `12cf61a8f507703fb66c365b7c12f88a1d27cca32e766fced7cff8256c0720a6`. F31–F33 Done/User105, egenacceptans3/3 från faktisk nativepark/fullslots/sparadinput/sammaSID/treDone och negativa serviceprov. Samlad suite773 PASS1351.52s/exit0; endast leveransdokument ändrades under körning, identisk produkt-/testkod verifierad. [PR #8](https://github.com/johanLstang/HerdrCoordinator/pull/8) återläst MERGED med faktisk no-ff-mainmerge `9f9b9c633a0d04ace2cdbbb7d146d0a506529bc8`, operation `72e37b5e-b4f0-403a-b474-2e31590d74ea`, exakta parents/identisk granskad tree. På faktisk mainmerge128 PASS322.52s/exit0 samt Ruff/build/README-configCLI/diff/56 exakta wheelmoduler/två policies/140 länkar/authscan PASS. Remote-main verifierad. TeamPlayer Donev11 först efter slutgrindar, slutlig beskrivning/status Donev12 återläst efter serverns trimning av avslutande blankrader. Bootstrap GitAdapter-undantag efter faktisk review/path/branch/bas/clean/SHA-kontroll, inga adopterade produktruns eller fabricerade runtimebevis. Misslyckade första prov/kontroller och verktygsfallback redovisas i [slutreview](docs/reviews/E-08.md); ingen dubbelmerge. Gamla resurser bevarade; fixtureepics inte mainintegrerade. Långlivad Integration-agent följer i E09/F34; F38/F47 är senare scope.

### Task F-31 Registrera blockerare och parkera Worker säkert

**Epic/fas/prioritet:** E-08 / 8 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `26abd83e-7e41-4a41-9524-c827011cbe1e`.

**Körbar:** Ja — E07 Done på main; X01/X02 och faktisk parkförmåga från F13/F26 finns verifierade och kontrolleras inför nytt avgränsat prov.

**Källa:** A §§23, 42; W §§16, 18, 22, 39. **Berör:** task_report_blocked, Herdr, persistens, TeamPlayer.

**Beroenden:** E-07. **Externa förutsättningar:** X-01, X-02 och verifierad parkförmåga från F-10/F-13.

**Arbetsinstruktion för Codex:** Implementera komplett blockerarflöde för Worker och review som kräver extern input. Spara orsak, efterfrågad input och ansvarig roll, skriv Attention och parkera registrerad session. Frigör slot först efter verifierad inaktivitet.

**Start och konkret avgränsning F31 (2026-10-09):** E07 Done v15, PR #7/main9ff5eb8/119 sluttester och alla fyra native taskberoenden Done verifierade. get_me/Write/User105 samt faktisk Herdr0.9.3/Codex0.162.0/HERDR_ENV1 kontrollerade. Coordinator startar E08 Active; Integration plockar F31 Active. Bootstrap GitAdapter skapade feature/epic-e08 och task/e08-f31 i separata rena worktrees från aktuell main4a4ebe114c2289911c446bd783a1c000805973c2. Manuella worktrees adopteras inte som produkt-runs. Worker implementerar endast F31 i task-worktreet.

**Implementationskontrakt F31:**

1. Inför en beständig Integration-tjänst för Attention. Worker rapporterar genom F16:s native provenance; Worker får inte stoppa runtime eller skriva TeamPlayer. Ett reviewbeslut om extern input binds till senaste faktiskt verifierade F18-context och aktuella task/epic-SHA före blockeringen. Routingrollen User/Integration/Coordinator anger nästa ansvar och ger ingen exekveringsbehörighet.
2. Spara orsak, konkret inputbehov, ansvarig roll och faktisk källreferens i en oföränderlig blockerarjournal före externa sidoeffekter. Bind samma project/epic/task/run, branch/worktree, Codex-session och aktuell startgeneration. Bevara v1-Worker-rapportens befintliga kontrakt och historiska blockerare.
3. F25 publicerar NeedsInput/Attention med rätt taskbindning, verifierad tilldelning och beständig status-/historiksynk. Nätfel lämnar synkavsikt och hindrar inte säker fysisk parkering. En lyckad parkering följd av synkfel återförsöker bara synken.
4. Parkera genom F13 och dess faktiska generation-/process-/pane-/sessionkontroller. Slot frigörs enbart av F13 efter bekräftad inaktivitet. Bevara session, branch, worktree, commits och tidigare state för F32. Timeout eller okänt runtimeutfall behåller reservation och konkret fel.
5. Upprepning, återöppnad SQLite eller förlorat returvärde använder samma blockerar-/stopp-/synkavsikter. Verifiera faktiskt sparat delresultat innan fortsatt steg; skapa ingen ersättningsrun/session och ge ingen implicit input eller resume. F29:s betrodda scheduler driver detta när den tar emot en verklig BLOCKED-rapport. Muterande MCP kräver registrerad Integration-principal; agenten kan inte skicka slot, inaktivitetsbevis eller en ny roll.
6. Kör negativa serviceprov för främmande roll/task, ändrad kontext/identitet, dubbel rapport, park-timeout och nätfel samt ett nytt avgränsat verkligt Herdr/Codex/TeamPlayer-parkprov i den redan godkända ofarliga reporoten. Bevara gamla fixture-resurser, använd nya faktiska F05-resurser/test-ID:n och en egen namngiven server. Dokumentera park-/synkbevis; F38:s miljögate och F47:s recovery levereras inte här.

[Detaljerat kontrakt och verifieringsplan](docs/attention/F-31-blockerare.md). F32 levererar sparad input/återupptagning och F33 det samlade native scenariot. F31 ändrar inte dessa leveransberoenden.

**Workerunderlag F31 (2026-10-09):** Beständig TaskAttentionService, strikt reviewfråga, F25-spegling med bevarad äldre historik, F13-stopp och samma-intent-recovery, F29-offlineparkering av redan ägd blockerare samt Integration-bundna MCP-anrop levereras. 29 inledande/utökade Attention/schedulerprov PASS/196.75s; efter offlineutökningen 90 scheduler/F25/F13/MCP-regressioner PASS/450.26s/exit0. Aktuell förstärkt servicegrind efter slotidentitets- och bevarad v1-storlekskontroll: 20 PASS/57.38s/exit0. Efter integration körs berörda kontroller igen. Ruff/build/configCLI/diff PASS. Native nytt försök2 faktiskt PARKED_AND_SYNCED: User105-fixturetask78dabe54, rune40c2627, SID01a1212b-1132-7f13-aa40-e3af437b129e, blockerare71d62a8a, F13-stopp246b0d5f, slot1→null efter fysisk bekräftelse; samma branch/worktree/commit och en start/assignment/stop/journal efter replay. Native taskNeedsInputv7, inte Done eftersom separat input/implementation återstår. Första harnessförsöket missade ACK efter felaktig upprepad Gitpreparation och är underkänt; actualTIMED_OUT/SID01a12125/parkstop8d3092d5/slotnull och alla gamla resurser bevaras, egen första server stoppad. Korrigerad harness använder ny separat F05-fixture och originaldeadline, inte fabricerad recovery. Ny server hc-f31-r2-20261009/shellpane bevaras för F32 med inaktiv Worker. [Nativebevis](docs/attention/F-31-prover.json) och [API/underlag](docs/attention/F-31-blockerare.md). Tasken förblir Active inför full review, faktisk Task→Epic-merge och integrationskontroller; kriterier och Done sätts först därefter.

**Resultat och kontrakt:** WORKING/REVIEWING → BLOCKED → PARKED. Parkering behåller session-ID, branch och worktree. TeamPlayer-nätfel hanteras genom synkavsikt. Parkfel eller okänt runtimeutfall behåller reservation och konkret fel, även om Kanban visar Attention.

**Acceptans**

- [x] **F-31.A1:** Komplett blockerarrapport sparas och publiceras på rätt task med inputbehov.
- [x] **F-31.A2:** Bekräftad parkering bevarar resurser och frigör precis taskens slot.
- [x] **F-31.A3:** Dubbel blockerarrapport, främmande task eller misslyckad parkering ger ingen osäker slotrelease.

**Verifiering:** Serviceprov med parkbekräftelse, timeout och TeamPlayer-fel samt verklig parkering.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Verifierad leverans F31 (2026-10-09):** Fullständig 15-filsreview APPROVED för task7711a6f99fc3c12956787007fb685abdf7468185 mot epic4a4ebe114c2289911c446bd783a1c000805973c2; 114525 bytes/SHA256 b67a9a44e3506f1d08edd4c5b7086d2e91970ae7a1fa267c22afbb00f55f997e. Faktisk GitAdapter no-ff-merge83b84959dde48f1d5042284609b596c0be1aebda, operation0a481240-381c-45b5-b8dd-12af66344d01; exakta parents och granskad tree verifierade. Eftertester Attention/scheduler32 PASS213.02s/exit0; Ruff/build/configCLI/54 exakta wheelmoduler/två policies/118 länkar/diff PASS. Native replay med exakt taskcommit PASS utan extra start/assignment/stop/journal. TeamPlayer återläst Donev5/User105. F31.A1–A3 verifierade, E08 egen acceptans1/3 och fortfarande Active. [Review och integration](docs/reviews/F-31.md). Bootstrapundantaget används endast för manuella utvecklingsworktrees. Native fixturetask kvar NeedsInput och egen r2-server/pane bevaras för F32; ingen produkt-Done fabriceras.

### Task F-32 Återuppta Attention med sparat beslut och ledig slot

**Epic/fas/prioritet:** E-08 / 8 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `41cb49c7-c172-4182-8d17-8ba2e255f07a`.

**Körbar:** Ja — F31 granskad/integrerad/Done på E08, E07 Done på main och faktisk parkerad native session bevarad; kontrollera externa villkor inför start.

**Källa:** A §§23, 42; W §§17–18, 22. **Berör:** worker_resume, slotkö, inputhistorik, status.

**Beroenden:** F-31. **Externa förutsättningar:** X-01 och X-02; samma-session-resume verifierad i E-03.

**Arbetsinstruktion för Codex:** Implementera resume_task/worker_resume för behörig Integration-roll. Spara beslutet, kontrollera session/worktree/branch och boka slot atomiskt innan Worker återupptas. Skicka beslutet till samma session och sätt WORKING/Active efter bekräftelse.

**Start och implementationskontrakt F32 (2026-10-09):** User105/Write, F31Done6 och samtliga native beroenden Done verifierade; E07Done15/main4a4ebe1, E08Active8. Egen ren task/e08-f32 från epicfa4001986667d3e3dcc4c468a8b749e97901f9e6. Integration plockade InProgressv2 före kod. Bootstrap-worktreet adopteras inte som produktrun.

1. Behörig Integration tar emot explicit strikt input-ID, blockerar-ID och svar. Spara oföränderligt svar/ansvarig anslutning och F31-källbindning före kontroll av externa resurser, kapacitetsreservation och runtimeeffekter; saknade resurser lämnar sparat beslut med konkret fel. Ett annat svar på samma ID eller en andra leverans till samma blockerare avvisas; nytt beslut kräver ny blockerare.
2. Kontrollera faktisk F31-journal/parkstop, oförändrad run/branch/worktree/SID, faktisk Git-HEAD före sändning och F05/F13-ägarskap. F13 reserverar atomiskt slot och återupptar exakt samma session. Full kapacitet ger WAITING_RESUME/Attention; ingen tredje Worker eller ersättningsrun.
3. F13 läser den verkliga väntande inputjournalen och lämnar PARKED/Attention efter fysisk resume. Ingen agentflagga kan styra detta. Spara korrelerad dispatchavsikt före enda sändning; aktuell runtime/generation/session och native ACK med exakt input-/blocker-/korrelations-ID krävs innan sparad fas återställs till Active. Reviewinput ger ingen approval eller föråldrad mergebehörighet.
4. Kända resume-/prompt-/ACK-/synkdelresultat återanvänds efter omstart. Okänd sändning observeras utan blind omsändning. ACK-timeout behåller beslut och reservation samt konkret åtgärd; bara faktiskt F13-stopp får frigöra slot. F25 kan inte publicera Active enbart för fysisk resume av en F32-input.
5. F29:s begränsade scheduler-tick driver befintlig verifierad inputjournal före vanlig rapporthantering, med färsk board och ursprunglig Integration-principal. Väntan på kapacitet/ACK blockerar inte andra tasks; offlineparkering behandlar inte en input-resumad PARKED-session som en ny blockerare. Ingen autonom inputleverantör eller dold loop införs. Integration-bundet MCP exponerar resume_task och worker_resume med strikt mål och beslut; Worker kan inte lämna slot/process-/rollbevis. Tjänsten kopplas in uttryckligen, ingen implicit extern loop.
6. Verifiera servicekedjan med kapacitetsrace, reopen, dubbelinput/resume, saknade resurser, okända externa resultat, stale identitet/HEAD/generation och rollkontroll. Nativeprovet återanvänder F31r2:s faktiska parkerade session och journal med explicit ofarlig operatörstestinput RETENTION_DAYS=7; detta är avgränsad fixturedata, ingen gissad produktpolicy. Gamla resurser bevaras; F33 levererar samlat två-Worker-Attentionprov och F38/F47 framtida gate/recovery.

**Resultat och kontrakt:** Input utan slot ligger kvar som väntande återupptagning i Attention. Varje svar har identitet och historik; dubbelt anrop skickar inte beslut eller start två gånger. Saknat worktree eller ej återupptagbar session kräver konkret åtgärd, inte en tyst ny Worker.

**Acceptans**

- [x] **F-32.A1:** Med svar och ledig slot fortsätter samma session i samma branch/worktree och återgår till Active.
- [x] **F-32.A2:** Med fulla slots väntar återupptagningen utan att en tredje Worker startas.
- [x] **F-32.A3:** Dubbel input/resume och saknad session/worktree hanteras utan extra run eller förlorat beslut.

**Verifiering:** Samtidiga resume/start-prov, återöppnad databas med väntande svar och verkligt resumeprov.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Workerunderlag F32 (2026-10-09):** Beständig InputDecision/task_resume, oföränderlig F31-källbindning, F13 inputmedveten fysisk resume utan tidig Active, korrelerad native prompt/ACK och F25-synk samt Integration-bundna resume_task/worker_resume levereras. F16 använder senaste input-ACK som rapportgräns. F29 driver sparad input med färsk board; väntande ACK blockerar inte andra tasks och offline tick återparkerar inte resumad generation. Aktuell scheduler14 PASS238.14s/exit0; runtime/Attention/F16/F25/MCP-regression130 PASS455.13s/exit0. 22 utökade resumeprov PASS77.89s/exit0; slutlig 23-provsgrind med explicit tvåfulla reservationer PASS78.89s/exit0. Ruff/build/configCLI/diff/56 exakta wheelmoduler/två promptpolicies/117 lokala länkar PASS. Första wheelpolicypathkontrollen använde fel katalog; korrekt force-include-mappning verifierades därefter, ingen produktändring behövdes. Native faktisk input77435f5b och F13-resume21115792, exakt SID01a1212b-1132-7f13-aa40-e3af437b129e/branch/worktree, User105-fixturetaskInProgressv9 först efter korrelerad ACK; replay ingen extra start/assignment/resume/input/blockerare. Native Worker levererade därefter faktisk source41acb205 och F18-reviewcontext ef4ef5b3, men fixture-Done/mainintegration hävdas inte här. [Kontrakt och operatörskedja](docs/attention/F-32-aterupptagning.md), [nativeunderlag](docs/attention/F-32-prover.json). F32 förblir Active inför full review, faktisk Task→Epic och eftertester. E08 är Active med egenacceptans1/3; fulla två-Worker-Attention-scenariot kommer i F33.

**Verifierad leverans F32 (2026-10-09):** Full18-filsreview/2137rader APPROVED för b749663494c96521272b0961f9da6e266f6456f3 mot epicfa4001986667d3e3dcc4c468a8b749e97901f9e6; komplett105070bytes/SHA256e2287d51c1def1d1020bb6156c868924c72b4f8d878e4270caf862fa78333c16. Faktisk no-ff-merge04fb88eae7601f253c8310f053ff2b67652fc93a, operationa892f894-6e01-4f8c-b350-80881d6f10d1, exakta parents/tree verifierade. Eftermerge37 resume/schedulerprov PASS245.99s/exit0; faktiska grindar Ruff/build/configCLI/diff/56 wheelmoduler/två policies/119 länkar PASS. Native replay på exakt source PASS; efter separat full1065bytesreview levererade samma Worker source41acb205 genom F20/F21: fixturemerge4af49438, eftertestd04abc5e och fysiskstopf11ebc24, native taskDonev11/User105/slotnull/sammaSID; egen hc-f31-r2-20261009 stoppad efter inaktivitet. Gamla resurser/historik bevaras. Utvecklings-F32 återläst Donev6 först efter faktiska eftertester. F32.A1–A3 verifierade; E08 egenacceptans1/3 och Active, F33 nästa. [Review och integration](docs/reviews/F-32.md), [faktiska fixtureslutbevis](docs/reviews/F-32-native-final.json). Historisk Active-snapshot bevaras som tidigare faktisk fas; fixtureepicen är inte mainintegrerad.

### Task F-33 Verifiera att Attention inte stoppar andra tasks

**Epic/fas/prioritet:** E-08 / 8 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `f7a0c038-4f49-48d0-ba09-fbca7bfe0e92`.

**Körbar:** Levererad — granskad Task → E08, nativeacceptans och eftertester verifierade; TeamPlayer Done återläst.

**Källa:** A §§42, 48; W §§16–18, 22, 27. **Berör:** Integrationsscenario, operatörsinstruktion.

**Beroenden:** F-32. **Externa förutsättningar:** X-01 och X-02; testepic med en tydlig blockerarfråga.

**Arbetsinstruktion för Codex:** Kör ett scenario där A blockeras, B fortsätter och C tar A:s slot. Lämna svar till A medan båda slots är upptagna och verifiera senare återupptagning. Dokumentera hur operatören ser blockeraren och lämnar beslut.

**Start och verifieringskontrakt F33 (2026-10-09):** Bootstrap Integration verifierade User105/Write, F32 Done7/merge04fb88ea samt övriga beroenden Done och E07 Done på main. E08 Active9. Egen ren task/e08-f33 från aktuell epicafc71c730bedf52fedf2faa2ece4c9172493a0c8; InProgressv2 före kod. Manuella utvecklingsworktrees adopteras inte som produktruns.

1. Bygg en avgränsad operatorharness och negativt prövad tidslinjevalidator för nytt verkligt Herdr/Codex/TeamPlayer-prov. Använd samma godkända ofarliga reporot, men nya F05-resurser, egna run-/test-ID:n, en ny namngiven server och separat SQLite. Bevara alla tidigare refs/worktrees/databaser. Ingen ny produktloop, autonom input/reviewleverantör eller schemaändring.
2. Tre oberoende fixturetasks A/B/C i ordningen A,B,C: A saknar avsiktligt RETENTION_DAYS och lämnar BLOCKED utan filändring; B och C implementerar små egna moduler/tester. C kan använda A:s slot utan att bero på A:s leverans. Verklig Worker-rapport, F31-journal/F13 fysisk parkbekräftelse och F25 NeedsInput krävs innan frigjord kapacitet räknas.
3. Spara explicit ofarligt operatörstestbeslut RETENTION_DAYS=7 genom F32 medan B och C har båda faktiska reservationerna. Kräv WAITING_RESUME/Attention och inga resume-/extra starteffekter. Läs tillbaka samma intent efter SQLite-återöppning; svaret är fixturedata inom scope, ingen gissad produktpolicy.
4. Den ansvariga testoperatören i Integration-rollen granskar fulla aktuella F18-underlag och lämnar separata explicita F20-beslut. Integrera B och därefter C genom F21 med nya aktuella task/epic-SHA, verkliga eftertester och fysisk inaktivitet. Under båda leveranserna ska A fortfarande vara PARKED/NeedsInput. Kör inte en ny scheduler-tick mellan dessa två explicita review/integrationsoperationer; ingen tidigare review återanvänds efter ändrad epicbas.
5. Därefter driver ett begränsat F29-tick den redan sparade inputjournalen med ursprunglig Integration-principal. F13 reserverar före faktisk samma-session-resume; F32:s korrelerade native ACK krävs före F25 Active. Leverera också A genom aktuell full review/F20/F21. Replay får ingen ny run/session/start/dispatch/input/merge.
6. Spara verklig tidslinje för state, slots, native process-/session-/worktreeidentiteter, parkstop, väntande input, ACK, aktuell review, mergeparents, eftertester, slutstopp och återläst User105/Done för alla tre tasks. Negativa validatorprov ska avvisa tidig release/resume, tredje/duplicerad slot/Worker, ändrad session/path, saknad/stale merge- och testgrund samt ofullständig Done. Dokumentera operatörens Attention/input/resume och eventuella synkavvikelser. E08 förblir Active till separat samlad slutreview/PR/mainmerge/slutverifiering.

**Nativeförsök 1 underkänt (2026-10-09):** Verklig A-park och fyra native B/C-överlappningar observerades, men operatörsharnessen slutade efter sitt yttre pollfönster medan C:s F15-ACK fortfarande väntade. Nästa observation kom efter originaldeadline; C blev TASK_START_UNVERIFIED och får inte räknas som verifierad start/Done. F13-stopp7a483951-46c4-4848-8a8d-b6b6dfbc7dad parkerade C fysiskt/slotnull och F25 publicerade verkligt NeedsInput. B parkerades genom separat aktuell F31-reviewfråga om underkänt prov; A kvar PARKED. Alla tre fysiskt inaktiva, egen hc-f33-20261009 stoppad och hela första fixtureepicen624484a7/tasks936974d1/8d3774cb/88cf5d89, SQLite/refs/worktrees/sessioner bevarade. Harnessen rättades till fortsatt begränsad observation av redan väntande starter utan ändrad F15-deadline eller extra transport. Ny separat F05/native r2-fixture61b8f12d/tasks7c770e2f/4c32b59c/871764bb körs; ingen adoption/reset/ersättning av felaktigt ID. Acceptans förblir0/3 tills hela nya provet är verifierat.

**Resultat och kontrakt:** Tidslinjen ska visa parkbekräftelse före slotrelease och bokning före resume. Kanban och runtime kan tillfälligt skilja sig under extern synk men skillnaden måste visas och avstämmas.

**Acceptans**

- [x] **F-33.A1:** B och C kan leverera medan A är parkerad och Attention.
- [x] **F-33.A2:** A:s sparade svar leder till samma-session-resume först när en slot är ledig.
- [x] **F-33.A3:** Samtliga tasks kan senare bli Done utan förlorade worktrees, dubbla Workers eller fler än två aktiva.

**Workerunderlag F33 (2026-10-09):** Ny explicit avgränsad operatorharness, negativ tidslinje-/boardvalidator, maskinföljbara faktiska nativebevis och operatörsinstruktion levereras. R2 verkligt PASS: Aparkstop98505af4, fullslots B2/C1 och sparad input921217b8 WAITING_RESUME utan native resume; Bmerge278e2b0a/Done7 och Cmergec300ee7a/Done7 medan A PARKED/NeedsInput; därefter F29 driver faktisk F13resumea6b30a1a i samma SID01a12174-220e-7d90-8b86-fe9362c6167f/branch/worktree, Active först efter korrelerad ACK. Afullreview141785aa mot c300ee7a, merge3f8326b3/eftertestfa6407ab/fysiskstop48d1a431/Done10. 78 tillgängliga native observationer inklusive12 B/C-Working-överlappningar med A parkerad,1 otillgänglig redovisad, max2 reservationer/native Workers. Tre exakta aktuella reviews/mergeparents/eftertester/stopp, original-/gamla resurser och fixture-main bevarade. Activeinputreplay ingen extra effekt; färdig taskresume INPUT_SCOPE_DENIED; scheduler-replay treDone utan ny merge. Separat kontrollerad validator-/startupgrind51 PASS1.16s/exit0. Första exportkontroll flaggade känd behörig utvecklings-F33-textsynk v3→v4; exakt UUID/versionspar/text-hash-manifest tillåter bara den redan utförda textändringen och inga status/owner/scopeändringar. Nativefixtureepic61b8f12d Active, ingen mainintegration. [Scenario och resultat](docs/attention/F-33-nativeprov.md), [faktiska bevis](docs/attention/F-33-prover.json). Utvecklings-F33 kvar Active inför full source-review, Task→E08 och eftertester; E08 fortfarande Active inför samlad slutleverans.

**Verifiering:** Verkligt Herdr/Codex/TeamPlayer-scenario med tidslinje, ID-jämförelse och verifierade merge-SHA.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Slutleverans F33 (2026-10-09):** Bootstrap Integration APPROVED source `73a9f9a4a528906628a7871a1d0d7837e391cc4e` mot epic `afc71c730bedf52fedf2faa2ece4c9172493a0c8`; komplett sju-filsdiff 343665bytes/SHA256 `151ef5d6a4013ac75eeb307e630627c87850c08b2eef6dc1ea2e318db4c77817`. Kod/test/prosa helt lästa; genererade publika fält semantiskt jämförda mot full faktisk export, SQLite-operationer och riktiga Gitparents. Faktisk no-ff-merge `20a692b5a5f9ae31bc816b31eee7688ecafe2973`, operation `3ffe434b-3d2f-434e-aec9-0fe041720d8c`, exakta parents/identisk tree verifierade. Merge lyckades före felaktig assertion av GitAdapters None-returvärde; resultat återläst, ingen dubbelmerge. På faktisk merge: `uv run --locked pytest tests/test_f33_timeline.py tests/test_f30_timeline.py -x` —51 PASS1.23s/exit0; Ruff/build/README-configCLI/diff PASS. Faktiskt native r2/fullslots/input/sammaSID/tre Done/replay/max2 styrker F33.A1–A3 och E08.A2–A3; 78 native observationer/12 B+C Working-överlappningar/1 otillgänglig öppet redovisad. Första underkända försöket bevarat, båda egna F33-servrar stoppade efter fysisk inaktivitet. Utvecklings-F33 Donev6/User105 återläst; E08 fortsatt Active, egenacceptans3/3 inför samlad slutreview/PR/mainmerge/sluttester. Manuella utvecklingsworktrees adopterades inte som produktruns. [Review och integration](docs/reviews/F-33.md).

## Epic E-09 Låt en långlivad Integration Agent driva en epic

**Fas:** 9. **Prioritet:** P1. **Kanban-status:** Done. **TeamPlayer Epic-ID:** `fd79802a-93dd-4b77-b4b4-71ba93060ad6`.

**Körbar:** Nej — slutreview, faktisk main-merge/slutverifiering och TeamPlayer Done är genomförda; ingen ny start. **Beroende:** E-08 Done på main.

**Källa:** A §§4.2, 19–24, 29, 31, 43; W §§7, 9, 20–30, 38–40.

### Resultat och omfattning

En Integration Agent kan själv välja körbara tasks, styra Workers, granska leveranser och lämna en samlat verifierad epic till Coordinator.

**Ingår:** Epicruntime, långlivad integrationssession, verktyg för scheduling/review och EPIC_READY_FOR_REVIEW. **Utanför:** Slutgodkännande, main-merge och automatiskt val av nästa epic.

**Gemensamma regler:** tillämpa samtliga sex kontrakt ovan och de ingående taskernas förvillkor. **Risk och beslutspunkt:** En långlivad agent kan återupprepa beslut eller missa externa ändringar. Verktygen måste behålla deterministiska villkor och aktuell kontext.

### Tasks och beroenden

| Task | Leverans | Taskberoenden utöver epicens beroende | Prioritet |
| --- | --- | --- | --- |
| F-34 | Starta en enda långlivad Integration Agent per epic | E-08 | P0 |
| F-35 | Låt Integration Agent styra tasks genom verktyg | F-34 | P1 |
| F-36 | Verifiera epicen och lämna komplett reviewunderlag | F-35 | P0 |
| F-37 | Verifiera en epic styrd av Integration Agent | F-36 | P1 |

### Epicacceptans

- [x] **E-09.A1:** En enda Integration Agent driver hela testepicens taskflöde genom orchestratorverktyg.
- [x] **E-09.A2:** Alla tasks är verifierat integrerade innan epicens samlade build/test/acceptans körs.
- [x] **E-09.A3:** EPIC_READY_FOR_REVIEW innehåller aktuell epiccommit och komplett underlag utan main-merge.

Epicen följer dessutom den gemensamma definitionen av Done. Acceptansen verifieras genom taskernas underlag och ett samlat prov av epicens resultat.

**Samlad nativeacceptans verifierad:** F37:s [fullständiga nativekvitto](docs/integration/F-37-native.json) och [granskade utvecklingsleverans](docs/reviews/F-37.md) bevisar E-09.A1–A3: en original Integration-SID driver tre actual taskleveranser genom scoped MCP; alla har review/no-ff/eftertest/stopp/slotrelease/färskDone innan F36 actual build/test/acceptans exit0; receipt10e64ff5/aktuell epic6b8e50a2/full rapport066f3f93 och oförändrad fixture-main. Native RPC-text klippt, full sparad rapport och exakt native slutrapport oberoende verifierade medan live. E09 är Active/3 av 3 och F34–37 Done; samlad892-source-suite PASS före kvarvarande slutreview/PR/main/slutverifiering. Nästa ansvariga roll Coordinator; F38 kräver E09 Done på main.

**Samlad utvecklingsverifiering:**892 sourceprov PASS2337.02s/exit0 på committad6d6526b;106 kod-/test-/konfig-/lockfiler oförändrade i aktuell epic. [JUnit](docs/reviews/E-09-source.xml), [slutreview](docs/reviews/E-09.md), [maskinunderlag](docs/reviews/E-09.json) och [PR#9](https://github.com/johanLstang/HerdrCoordinator/pull/9). Ruff/build/READMECLI/62 exakta moduler/tre policies/länkar/authscan/taskreviewbindningar/schema-lock PASS. Coordinator granskar aktuell epic/main; faktisk main-merge/slutverifiering och Done-synk återstår.

**Coordinator godkänd slutreview och faktisk mainintegration 2026-10-11:** APPROVED source `52b5536d8d99d90c7b4be8bf27a649454ec02e50` mot main73f64767; full57-filsdiff874807bytes/hashf5ee9b08, sparad faktisk fullreview utan blockerande fynd. GitAdapter/common-lock no-ff `3566f263592b9fe3c618ba06b193b3c382d57103`/op `5b95e42f-bcfc-4f51-8f5a-87f9c506ec90` med exakta parents/marker/identisk reviewed tree.892 sourceprov PASS2337,05s och3 relevanta main-efterprov PASS38,58s/exit0; Ruff/build/READMECLI/rättimportkälla/wheel62/tre policies/183 länkar/authscan/taskreviewbindningar/106 oförändrade källfilshashar/schema-lock PASS. [PR9](https://github.com/johanLstang/HerdrCoordinator/pull/9), [slutreview](docs/reviews/E-09.md), [efter-JUnit](docs/reviews/E-09-post.xml). Remote-push/PR-merged/färsk TeamPlayer Done/textsynk återstår; E09 Active medan synken färdigställs, känd merge görs inte om.

**Verifierad slutleverans:** E09 Done11 efter färsk statusCAS/återläsning; [PR#9](https://github.com/johanLstang/HerdrCoordinator/pull/9) closed/merged med exakt mergecommit `3566f263592b9fe3c618ba06b193b3c382d57103` och granskad source52b5536d. Remote-main/verifierad ancestry/clean och source892/mainpost3/övriga grindar PASS; egenacceptans3/3. Tidigare Active-/PR-/synkväntan ovan är leveranshistorik. Aktuell epictext synkas separat med färsk version; inga Git-operationer upprepas. F38 är nästa kandidat från aktuell verifierad main, D02/F17-runtimegate består före autonom drift.

### Task F-34 Starta en enda långlivad Integration Agent per epic

**Epic/fas/prioritet:** E-09 / 9 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `678fb877-d9c7-4d07-a182-9ee79cc0cbdc`.

**Körbar:** Nej — verifierad och integrerad till E09; ingen ny start.

**Källa:** A §§4.2, 19, 29, 31, 43; W §§6–7, 38, 40. **Berör:** epic_start, EpicRun, Integration-prompt, Herdr.

**Beroenden:** E-08. **Externa förutsättningar:** X-01 och X-02; registrerade rollanslutningar enligt F-04.

**Arbetsinstruktion för Codex:** Implementera epic_start som skapar eller återfinner epicruntime och en långlivad integrationssession. Leverera epicmål, tasklista, acceptans, beroenden, källor och rollbegränsningar. Bind anslutningen till rätt epic genom MCP-policy.

**Start och implementationskontrakt F34 (2026-10-09):** User105/Write, E08Done12/PR8/main9f9b9c6/128 sluttester och F31–F33 Done verifierade. Färsk main73f64767b6196d5b0786b41b6dbdf39b8a8f5fe7 exakt origin; rena separata feature/epic-e09 och task/e09-f34 skapade genom bootstrap-GitAdapter, inga adopterade produktruns. E09 Active7; F34 InProgress2 före kod. Herdr0.9.3/Codex0.162.0/HERDR_ENV1 och godkänd ofarlig reporot kvar tillgängliga.

1. Coordinator-only epic_start skapar/återfinner registrerad F05-EpicRun, startar en enda riktig F11-Integration-runtime utan Worker-slot och sparar ägarskap/konfiguration före extern effekt. Alla startanrop för samma epic delar ett lås; annan konfiguration/principal/run eller främmande scope avvisas, inte adoption.
2. Ett strikt versions1-kontrakt från betrodd operatör innehåller epicmål, fullständiga taskspecifikationer i prioriteringsordning med prioriteter/beroenden, källor, acceptans, externa villkor och projektinstruktioner. Versionshanterad Integration-policy följer med. Toolargument kan bara välja redan konfigurerad scope; agenten får inte ersätta specifikation/principal eller påstå runtimefakta.
3. Använd F05/F11 och verkliga branch/path/session/process-fakta. Spara exakt uppdrag/hash/baseline/correlation/deadline före enda dispatch; korrelerad native Integration-ACK i samma session krävs före registrerad färdig start. Epicen Active vid registrerad start är inte en taskstart eller epic-Done. Samma-session, ingen Workerkapacitetsreservation och inga task-/mainmerger inom denna feature.
4. F04:s operatörsregistrerade Integration-principal binds beständigt till just epicrun och faktisk session/assignment. MCP-policy använder betrodd anslutning och sparad registrering, aldrig rollsträng/ACK som behörighetskälla. Integration kan läsa/begära tillgängliga taskoperationer enbart inom egen epic, aldrig starta annan epic, mainmerge eller skriva Workers worktrees.
5. Dubbel start, SQLite-reopen, avbrott efter workspace/start/dispatch/ACK och okänd transport observerar samma avsikter utan extra runtime eller omsändning. Timeout/saknade/ändrade resurser ger spårbart kvarvarande steg; inga fabricerade sessions-ID:n eller automatiskt förlängda deadlines. Schema2/uv.lock bevaras. CLI öppnar ingen dold extern eller långlivad loop; F35 levererar agentdriven styrning och F36/F37 samlad överlämning/nativeflöde.
6. Serviceprov använder riktig temporär Git/SQLite och kontrollerad nativegräns: komplett kontext, konkurrerande start, unik ägare, främmande roll/projekt/epic, oförändrad resurs efter retry/reopen, ändrad spec/process/SID/prompt/ACK och okända resultat. Separat verkligt sessionsprov får egen namngiven server, nya F05/native test-ID:n och separat SQLite i redan godkänd ofarlig reporot; lämna explicit ofarligt observation/ACK-uppdrag, inga produkt-Workers eller autonoma reviewbeslut. Bevara gamla resurser och redovisa riktiga runtime-/MCP-resultat separat. F38/F47:s gate/fullrecovery ingår inte.

**Resultat och kontrakt:** En epic får en ägande Integration-session. Dubbel start återanvänder matchande runtime. Integration Agent får begära taskoperationer för egen epic men aldrig main-merge eller skriva i Workers worktrees. Epic sätts Active när starten är registrerad enligt workflow.

**Acceptans**

- [x] **F-34.A1:** Giltig epic får en registrerad Integration-session och komplett uppdrag med aktuell branch.
- [x] **F-34.A2:** Två startanrop ger en enda ägande session och EpicRun.
- [x] **F-34.A3:** Fel projekt/epic och Integration-anrop för annan epic avvisas utan sidoeffekter.

**Verifiering:** Worker: 134 service-/regressionsprov PASS64.20s/exit0 (43 F34, MCP, F05, F11, F13 och persistens), inklusive två konkurrerande startanrop med separata SQLite-anslutningar. Riktig F04-/F05-/Herdr0.9.3/Codex0.162.0-/SDK-kedja gav en session och en native turn; återstart/reopen återanvände samma ägare. Främmande scope och Integration-start/mainmerge nekades. F13 bekräftade fysisk stop innan egen server stoppades; resurser bevarade. [Start/recovery](docs/integration/F-34-start.md), [verkligt native underlag](docs/integration/F-34-native.json). Bootstrap Integration APPROVED source e8b2dc2a23fbf514cbfda61c41342261af3adfe5 mot 73f64767b6196d5b0786b41b6dbdf39b8a8f5fe7; full 13-filsdiff73807bytes/1445rader/SHA256bb2cf89eff008f07c56bd241668b35a64fa1e977b2b83c68040628d9b6704349. Faktisk no-ff Task → E09 `969de88d91bee32231d81e980a97b643c2ad40fa`/op `f3d9e533-dde3-4910-b8e2-9085dbb2bd7a`, exakta parents och identisk sourcetree. 134 eftertester PASS65.46s/exit0; Ruff/build/READMECLI/diff/58 exakta wheelmoduler/tre policies/130 länkar/authscan PASS. TeamPlayerDone5/User105 återläst. [Review/integration](docs/reviews/F-34.md). E09 Active8/egenacceptans0/3; F35 nästa.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

### Task F-35 Låt Integration Agent styra tasks genom verktyg

**Epic/fas/prioritet:** E-09 / 9 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `7f990cb9-be35-485f-a9bc-a3ff468de448`.

**Körbar:** Nej — granskad, faktiskt integrerad till E09 och slutverifierad; ingen ny start.

**Källa:** A §§4.2, 5, 17–23, 43; W §§7–10, 20–28, 39. **Berör:** MCP, scheduler, Review, Integration-policy.

**Beroenden:** F-34. **Externa förutsättningar:** X-01 och X-02 för det verkliga flödet.

**Arbetsinstruktion för Codex:** Koppla Integration Agent till task_get_next, task_start, review, ändringsbegäran, taskmerge och resume. Ge aktuell task/slot/runtimeöversikt efter varje operation. Låt agenten välja bland verifierat körbara kandidater medan servicekontrollerna verkställer besluten.


**Start och implementationskontrakt F35 (2026-10-09):** User105/Write, E09Active8, F34Done6/no-ff969de88d/134 eftertester/native och E08Done12/PR8/main verifierade. Ren separat task/e09-f35 från aktuell E09metadata5d7f968; plockad InProgress2 före kod. Bootstrapundantaget gäller bara manuella utvecklingsworktrees, inga adopterade produktruns.

1. En betrodd operatörsfactory kopplar F34:s registrerade Integration till befintliga F27/F29/F15/F16/F18–F21/F25/F31/F32-services och MCP. Scope/ägare/spec/config och faktisk sessionkontroll gäller före varje agentbegärd mutation; ingen agentroll eller tasktext ersätter principalen. F35 bygger ingen dold CLI-loop eller generell recovery.
2. Agenten kan själv välja en av verifierat körbara tasks och begära start med konfigurerad specifikation. Färsk TeamPlayer User-tilldelning/epicstatus, kompletta beroenden, aktuella Gitbevis och reserverad unik Worker-slot kontrolleras genom befintliga services innan native start. Max två Workers; Integration räknas inte som Worker. Samma F29-lås serialiserar kritiska styrbeslut.
3. Review/changes/approval/Task→Epic-merge, blockerare/parkering och explicit samma-session-input/resume går genom respektive service med färska board-/context-/SHA-fakta. Stale approval, främmande epic, för tidigt beroende och oregistrerad/stoppad Integration nekas. Ingen shellmerge, direkt Worker-TeamPlayer-skrivning eller mainmerge. Godkännande är ett explicit granskningsbeslut bundet till faktiskt komplett aktuellt underlag.
4. Efter varje operation lämnas säkert faktiskt resultat plus färsk epic/task/slot/runtimeöversikt, tillgängliga nästa operationer och konkreta blockerarkoder. Misslyckad översikts-/boardsynk får inte dölja redan känd Git/runtimeeffekt eller orsaka omkörning. Okända externa resultat observeras genom befintliga journaler; inga nya generella state-/schemaflaggor eller fabricerade framgångar.
5. Operatören kan explicit ge den inbyggda Codex-sessionen ett lokalt scoped stdio-MCP-startkommando. Kommando/profil/DB/nätkonfiguration ligger utanför agentens argument och får inte innehålla credentials i prompt/argv/logg. Host får ansluta före startup-ACK men taskverktyg är spärrade tills F34:s faktiska registrering är verifierad. Worker-runtime behåller separat profil/sandbox och får ingen Integration-anslutning.
6. Serviceprov med riktig Git/SQLite, inspelade/kontrollerade agentförslag och faktiskt MCP-SDK täcker start/ledig slot, beroenden, stale review, Attention/resume, främmande principal och återförsök/okända utfall. Separat nativeprov får ny avgränsad TeamPlayer-testepic/User105-tasks, ny F05/F34-run, namngiven testserver och godkänt ofarligt repo; agenten anropar verkliga scoped verktyg och resultat jämförs med faktisk journal/Git/runtime/board. F36/F37:s samlade epicacceptans/överlämning och F38/F47:s fulla gate/recovery återstår.

**Resultat och kontrakt:** Agenten bygger inte egen shelllogik för kritiska operationer och implementerar normalt inte tasks. Alla svar visar aktuell state, nästa tillåtna operation och konkret blockerare. Repetition av beslut är säker; systemet kräver inte att agenten själv minns senaste commit.

**Acceptans**

- [x] **F-35.A1:** Agenten kan starta två oberoende tasks, hantera review/fix och fylla ledig slot via verktygen.
- [x] **F-35.A2:** Förslag att starta beroende task för tidigt eller använda stale approval avvisas deterministiskt.
- [x] **F-35.A3:** Attention/resume och taskstatus hanteras genom rätt services och utan direkt TeamPlayer-skrivning från Worker.

**Verifiering:** Scenario med inspelade agentsvar plus verkligt prov av verktygsstyrt taskflöde.

**Bevarat tidigare hinder 2026-10-09:** GitKraken `PermissionRequest` i operatorns `~/.codex/hooks.json` väntade på `herdr_coordinator.task_start` i native F35 r2-provet. Codex-tråden registrerar därefter `user cancelled MCP tool call`; hosten fick ingen startbegäran. Färsk SQLite/native/board-avstämning visar noll taskruns/Workerstarter/merger. Read-only `integration_overview`, `task_get_next`, `policy_check` och `runtime_status` anropades faktiskt av Integration. Fixturemetadata rättades före start till exakt registrerad LocalTaskSpec; A/B är körbara och C har DEPENDENCY_NOT_DONE.

**Prov och nästa åtgärd:** Lokal implementation/MCP-SDK/riktig Git/SQLite finns i task/e09-f35; 134 samlade tester/exit0, Ruff/build/README CLI-check/exakt wheel60moduler/tre policies/97 länkar/authscan passerade. Slutligt kontrollpaket mot senaste controllerkoden passerade dessutom 19 tester/exit0 på 336,54 s. Första nativeprovets saknade HERDR_ENV rättades, inga Workers startade där och F13-stopp3ce530e8 lyckades. R2 använder ny run `a5ed4f2a-1297-4d5b-9ec9-f4c500e05a76`, session `01a121e7-491d-7c53-aab1-a68e1c60b8db`, fixtureepic `690c899f-b1c9-4a26-adae-8db68cd7ff22` och separat server `hc-f35-r2-20261009`. F13-stopp `d3dc8f8d-97eb-4bce-a72d-05cb8ecfb4d4`/SUCCEEDED och fysisk STOPPED återlästes innan egen server stoppades. Alla refs/worktrees/SQLite/sessioner/fixtures bevaras.

**Återupptaget 2026-10-10:** användaren har uttryckligen begärt fortsatt prov och bekräftat att GitKraken kör på Pi:n. F35 InProgress7/User105, E09 Active8. F13 avvisar återupptagning av r2 före sidoeffekt med RUNTIME_PANE_CHANGED: serveromstarten ersatte terminal term_65d6c6f4a77db1 med term_65d7c13e156071. Originalets verifierade stopp, session, SQLite och refs bevaras; inga resume-operationer eller taskruns skapades. Bindningen ändras inte i databasen och den gamla runtime adopteras inte.

Integration-operatören startar därför ett nytt isolerat F05/F34-prov r3/run `eaac9f71-c484-42e2-8af6-2324a9ea9198`, lokalt projekt f35-probe-r3/epic f35-epic-r3, på den egna redan startade servern hc-f35-r2-20261009. Samma godkända ofarliga repo och samma externa fixtureepic/tre ännu Pending-tasks används; ingen ny boardtask ersätter ett gammalt ID. Ny privat operatorprofil/konfiguration och SQLite ligger separat. Den nya native-sessionen skall själv anropa de scoped verktygen; verklig GitKraken-behörighetsbegäran kräver operatörens beslut. Därefter verifieras två-Worker-start, beroenden, review/fix, Task→Epic, eftertester, fysisk stopp och boardmirror. [Arbetsgång](docs/integration/F-35-control.md), [provstatus](docs/integration/F-35-progress.json). Ingen READY_FOR_REVIEW, utvecklingstaskmerge eller Done ännu; F36/F37 väntar på beroendet. E09 Active/0 av 3 egna kriterier. Ingen ändrad arbetsordning.

**Tidigare externt beslut 2026-10-10:** GitKraken get-session bekräftar PermissionRequest/blocked sedan 13:09:23Z för mcp__herdr_coordinator__task_start i faktisk r3-session 01a125ed-dc9c-78a2-9f3a-ab8cb507fcc7. Read-only integration_overview/task_get_next har körts; första startbegäran skall prova beroende C. Noll taskruns/Workers/merger i faktisk SQLite. F35 NeedsApproval9/Attention, E09 Active8. Användaren har fått exakt begäran/session; användaren godkänner i GitKraken på Pi:n, därefter verifierar Integration samma väntande anrop. Sessionen och den egna servern lämnas igång; ingen automatisk replay, omstart eller hookbypass. Produktkod oförändrad, diffkontroll/exakt wheel60moduler/tre policies/97 länkar/credentialscan PASS vid återupptagningen. F36/F37 väntar fortsatt.

**Tidigare diagnos av saknad Allow-knapp 2026-10-10:** skärmbilden visar rätt r3-worktree men inga agentstatus-/permissionkort. Pi:ns installerade paket är gitkraken12.4.0 (dpkg-query); CLI3.1.76 verifierar Codex upptäckt/hooksInstalled=true och samma PermissionRequest fortfarande blocked. GitKrakens [versionshistorik](https://help.gitkraken.com/gitkraken-desktop/current/) anger Codex live-status och Allow/Deny först i12.4.1. Operatören behöver därför uppdatera Desktop till minst12.4.1, kontrollera Codex Plugin under Preferences > External Tools > Agent Status Integrations och därefter godkänna den faktiska task_start-begäran. Ingen applikationsuppdatering eller hookändring utfördes här. open-session levererade inte till en matchande Desktop-vy; efter uppdatering skall även kopplingen kontrolleras (cachad matchedWorkspacePath pekar på projektroten medan native cwd är fixture-worktree). Väntande session/server bevaras, ingen ny start eller replay. F35 NeedsApproval/Attention och E09 Active kvarstår.

**Återupptaget efter VNC-avbrott 2026-10-10:** installerat Desktop-paket12.6.0 verifierat. Användaren rapporterar att approval syntes före VNC-krasch och sedan försvann. Faktisk avstämning visar r3-server NOT_RUNNING, båda registrerade processerna borta, Codex-kontrollturn interrupted och GitKraken session ended. Ingen task_start-retur/TaskRun/Worker/merge finns; samma tre externa tasks är Pending2/User105. Orsaken till serveravslutet är inte fastställd. R3-SQLite, session, branch och worktree bevaras utan fabricerat F13-stopp eller adoption/recovery av gamla resurser.

Ny separat F05/F34-run r4 `c6e2d60a-fd95-4a85-ae8d-fa93d927f82a`, lokalt f35-probe-r4/f35-epic-r4, startas på egen hc-f35-r4-20261010 som fristående headlessprocess. Samma godkända fixture-repo/main d4215a26 och samma externa epic/tasks används; privat ny profil/konfiguration/SQLite, ingen ny ersättningstask. User105/Write, E09Active8 och färsk board kontrollerade; F35 InProgress12/Active. Ny native registrering och ett nytt explicit kontrolluppdrag skall verifieras innan någon effekt intygas. GitKraken-beslut hanteras fortfarande av användaren i aktuell12.6.0-UI. F36/F37 väntar på verifierad F35, ingen ändrad arbetsordning.

**Aktuell registrerad provsession efter omstart 2026-10-10:** r4 hann registrera F11-runtime men Codex visade uppdateringsläge, körde npm-uppdatering och avslutades med "Please restart Codex" före F34-ACK. Båda registrerade processer är borta, ingen TaskRun/Worker/merge. Originalets PENDING/DISPATCH_REQUESTED/transportUNKNOWN bevaras och ingen gammal dispatch replayas; F13-stopp/intyg fabriceras inte. CLI är nu faktiskt0.162.1. Ingen separat update-/securitydialog har uttryckligen besvarats av operatören; terminalutfallet och startjournalen sparas som begränsning i runtimeprovet.

Ny isolerad r5/run `2af2b927-c6a3-4b44-a9b8-b1ae8bc8e5c1` har F34 REGISTERED med faktiskt original-ACK, session `01a1263d-e132-7a43-9aba-2c94bb228b87`, Integration hc-3d63c5eda997457790f57a45 och branch `feature/epic-f35-epic-r5`. Samma egna headlessserver hc-f35-r4-20261010, godkända fixture-repo och samma tre Pending-fixturetasks används. Ny privat profil/SQLite/worktree, inga adopterade resurser eller ersättningstasks. Ett nytt explicit kontrolluppdrag skickas först efter denna registrering; faktisk GitKraken-begäran skall avstämmas i12.6.0. F35 InProgress12/Active, E09 Active. Tidigare r3/r4-försök bevaras, F36/F37 väntar på verifierad F35.

**Tidigare väntan på konkret r5-godkännande 2026-10-10:** GitKraken12.6.0 bekräftar PermissionRequest för mcp__herdr_coordinator__task_start/blocked sedan14:37:29Z, session01a1263d-e132-7a43-9aba-2c94bb228b87. matchedWorkspacePath är nu exakt den registrerade r5-worktree-sökvägen. Read-only integration_overview/task_get_next har faktiskt anropats. Ny Allow-begäran skickad till användaren för kort feature/epic-f35-epic-r5; första begäran skall prova tidig beroende-C-avvisning. F35 NeedsApproval14/Attention, E09Active8. Ingen TaskRun/Worker/merge innan gate; server/session hålls igång. Nästa ansvariga roll användaren för UIbeslut, sedan Integration för faktisk verifiering. Ingen ändrad arbetsordning, kod eller acceptansmarkering.

**Återupptaget efter godkännande 2026-10-10:** användaren bekräftar aktuellt Allow med "Klart". R5-run/session/task_start-dialog verifierades oförändrade; operatören bekräftade det enskilda native Allow enligt beslutet. Ingen bredare session/global Always allow valdes. Färsk User105/Write och E09Active8 kontrollerade, F35 InProgress16/Active. Fortsätt faktisk nativeverifiering från befintlig journal utan ny start/dispatch av Integration. Acceptansmarkering och utvecklingstaskmerge väntar på observerat fullständigt resultat.

**Godkänd r5-session och faktisk framdrift 2026-10-10:** användaren godkänner uttryckligen verktygen för r5-provsessionen. Operatören väljer Allow for this session för scoped task_start och task_schedule i samma registrerade Integration-session; inget globalt Always allow. C:s tidiga start nekades faktiskt med DEPENDENCY_NOT_DONE utan Worker. A och B startades genom verktygen i två separata Worker-sessioner (01a1264e-286c-7e02-a045-fca7dd7f2ad5 respektive 01a1264e-7619-7c92-ab65-995e5b1837a0), med reserverade slots1/2. Båda har lämnat första native rapporten; task_schedule har faktiskt returnerat. Review/fix, integration, eftertester, fysisk stopp och boardavstämning återstår. F35 Active/InProgress16, E09 Active; inga kriterier eller Done markeras före full verifiering.

**Kontraktsförtydligande efter nativeprov 2026-10-10:** båda Workers skickade faktiskt exakt korrelerat WORKING-ACK i avslutade Codex-turns före sina 45-sekunders-deadlines. GitKraken-gate på efterföljande scheduleranrop fördröjde observationen; F12 kontrollerade observationstid före det redan existerande beviset och journalförde ACK_TIMEOUT. F35 skall kunna stämma av sådan känd leverans utan redispatch: endast exakt befintlig prompt/session/correlation och en fullständig native-turn vars betrodda completion-tid (med sekundupplösningens övre gräns) ligger före ursprunglig deadline får bekräfta ACK efter timeout. Saknad/felaktig/sen tidsstämpel, främmande session/prompt/ACK eller otillräckligt runtimebevis förblir nekade. Aktuella runtime-/slot-/Gitkontroller består; inga manuella stateändringar eller ny dispatch. Scheduler återupptar endast sitt verifierade startsteg efter denna avstämning. Gammal fixtureinstruktion om prefix hanteras som verklig BLOCKED-input genom ordinarie Attention/resume, med uttryckligt operatorbeslut Hej och oförändrat F35-taskscope. Separata tester verifierar sen observation av tidigt ACK, verkligt sent ACK och samma intent utan dubbla effekter.

**Verifierad ACK-avstämning och native Attention 2026-10-10:** 38 assignmenttester/exit0 (61,27 s), sju slutliga tidsgränsfall/exit0 (13,99 s) och separat controllerprov av pausad originalstart/exit0 (26,98 s). Det senare provets första assertion räknade även legitim schedulerstart av B; slutprovet jämför endast effekter över A-retry. Ruff, README CLI-check, build, exakt wheel60moduler/tre policies/97 länkar/credentialscan passerade. Integration-operatören använde rättad F12-kod för faktisk avstämning av båda ursprungliga dispatch-ID:n/ACK i SQLite; samma sessioner, inga nya uppdrag eller Workers. Pågående native-MCP-host behåller sin tidigare inlästa F12-kod och använder därefter de bekräftade journalerna; denna gräns redovisas uttryckligen. Native-agentens task_schedule samlade BLOCKED-rapporter och parkerade faktiskt A/B; TeamPlayer NeedsInput9 för båda, C Pending2. Prefixet Hej har lämnats uttryckligen för ordinarie resume i samma sessioner. Full review/fix/integration/Done återstår; F35 Active/InProgress18, E09 Active.

**Samma ACK-kontrakt för input och korrigering 2026-10-10:** native samma-session-resume visar samma sena observationsrisk i F32, trots faktiskt tidigt ACK. Den snäva tidsbevisregeln ovan gäller också sparade input- och ändringsbegäranden; originalets prompt, input/review-ID, korrelation, runtimegeneration och session kontrolleras utan ny dispatch/deadline. Ett verifierat ACTIVE_AND_SYNCED-resultat för exakt sparad input återför endast den berörda F29-tasken från PAUSED till OBSERVING; ingen ospecificerad scheduler-recovery. Efter verifierad kodändring får operatören stoppa och återuppta samma registrerade Integration-session genom F13 för att ladda aktuell stdio-host. Faktiskt stopp, ny processgeneration, oförändrat SID/config och F34-registrering verifieras; Worker-sessioner, journaler och arbetsläge bevaras. Detta är ingen adoption eller ersättningsrun.

**Tidsbevis för ACK i längre native-turn 2026-10-10:** A skickade sitt input-ACK innan deadline men avslutade implementationsturnen senare. En completion-stämpel kan därför inte ensam avgöra ACK-tiden. CodexAdapter får komplettera betrodd thread/read-metadata med tidsstämpeln för exakt samma assistant response_item i den av Codex angivna lokala sessionjournalen. Läsningen är begränsad och read-only, kräver rätt sessionsrot, icke-symlink reguljär fil, rätt session/cwd/turn/item-ID och exakt meddelandetext; inga råa sessionsmeddelanden eller credentials returneras/loggas. Endast detta korrelerade ACK:s faktiska UTC-tid inom originalets dispatchfönster får avstämma timeout. Saknat/motsägande/otillräckligt tidsbevis förblir nekad timeout. Denna adaptergräns verifieras separat; completion-bevis är fortsatt en konservativ fallback. Ingen agent kan leverera en tidsstämpel som verktygsargument.

**Aktuell native granskning och verifiering 2026-10-10:** båda originalens sparade input har faktiskt återlästs av Integration via resume_task och returnerat ACTIVE_AND_SYNCED/board_sync CONFIRMED, med oförändrade SID. Per-anrop-factory med färsk verklig TeamPlayer-anslutning fungerar; tidigare förlorad retur bevaras och orsaken är inte fastställd. A:s ursprungliga pytest-miljöfel rättades genom explicit PATH till redan installerad projekt-venv; Worker körde faktiskt om samma pytestkontroll (fem tester/sex subtester PASS) och unittest14 PASS på oförändrad ren ed25a41c. Det tidigare felet redovisas i ny rapport, README saknas fortfarande för verklig review/fix. B:s fullständiga aktuella context932e15eb har hämtats och fått native task_approve APPROVED; taskmerge/eftertester/stopp/boardsynk återstår. B granskas oberoende medan A verifieringsmiljö förtydligas; C kräver fortfarande A Done. Sex slutliga input-/correction-tidsfall/exit0 (31,83 s) verifierar aktuell kod separat. F35 InProgress21/Active, E09 Active8/0 av 3; inga acceptanskriterier eller utvecklingsmerger är ännu klara.

**Nativeprov komplett, utvecklingsreview återstår 2026-10-10:** samma Integration-SID styrde faktiskt tre tasks genom scoped MCP. A/B startades med max2 reserverade Workers; tidig C nekades. Native Attention/parkering, originalinput/samma-SID-resume, komplett review/numrerad README-fix i samma A-SID och nya aktuella godkännanden verifierade. B/A/C har faktiska no-ff-merger e4a6f3b7/d2e9fcf1/cba439a1, oberoende eftertest exit0, fysisk Worker STOPPED och färsk TeamPlayer Done15/18/15. C återfyllde frigjord slot efter verifierad A Done. Fixture-main d4215a26 är oförändrad och fixtureepic Active. Full [nativehistorik och Git/SQLite/board-avstämning](docs/integration/F-35-native.json) bevarar operatorns separata original-ACK-avstämning, transportproblem, två F13-hostreloads, extern prefix-/testmiljöinput och rapportförtydliganden. Operatorns felaktiga originalbas-instruktion korrigerades mot worker_source: fillistan avser registrerad inkommande epicbas, inte enbart senaste README-commit eller ärvda B-filer. Inga felaktiga rapporter godkändes. Slutlig aktuell sourcegrind39 PASS159,39s/exit0. Integration stoppades genom F13 e4b7e451/SUCCEEDED och faktisk STOPPED före bara egen namngiven serverstop; alla refs/worktrees/SQLite/sessioner bevaras. F35 Testing23/Active och E09 Active8/0 av 3; utvecklingens fullreview, Task→E09 och eftertester återstår. F36 är nästa efter verifierad Done.

**Verifierad utvecklingsleverans 2026-10-10:** Bootstrap Integration APPROVED source `cc0252a8585e15e0b6c9ece7f3b938aa6fa998c5` mot E09 `5d7f96830c75c5b1c371602fd47e28019f8c290e` och aktuell main `73f64767b6196d5b0786b41b6dbdf39b8a8f5fe7`. Full23-filsdiff230694bytes/4856rader/SHA256 `f98cc30e386eb09ed9411a542c101e21c2ea0fa97c931f8bf5b96f3b5205291c`; faktisk GitAdapter no-ff Task→E09 `caefaff24c785721a507c58447229f28da5c5aab`/op `7c175475-cf6e-4f03-a650-144c3ca8b9bf`, exakta parents/identisk reviewed tree. Samma39 source-/posttester PASS159,39s/131,02s exit0; Ruff/build/READMECLI/60 exakta wheelmoduler/tre policies/99 länkar/authscan PASS. [Review och integrationsunderlag](docs/reviews/F-35.md) och [maskinläsbar review](docs/reviews/F-35.json). F35.A1–A3 uppfyllda och TeamPlayer Done25/User105. E09 Active8/egenacceptans0/3; F36 nästa utan parallell implementation. Tidigare hinder/rapport- och operatorfel ovan är bevarad historik.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

### Task F-36 Verifiera epicen och lämna komplett reviewunderlag

**Epic/fas/prioritet:** E-09 / 9 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `e8e489aa-0235-436a-adc0-4c61703dab9e`.

**Körbar:** Nej — granskad, integrerad och verifierad; TeamPlayer Done/User105. F37 är nästa. Tidigare start/prov nedan är bevarad historik.

**Källa:** A §§24–25, 43; W §§29–31. **Berör:** epic_complete, epicacceptans, testkörning, rapport.

**Beroenden:** F-35. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera samlad epicverifiering när alla ingående tasks är Done. Kör betrodd build/test/acceptanskonfiguration och sammanställ taskresultat, reviews, merge-SHA, diff mot main och kända begränsningar. Persistéra EPIC_READY_FOR_REVIEW med aktuella commits.

**Resultat och kontrakt:** Taskmedlemskap och acceptansversion ingår i underlaget; ny eller återöppnad task gör det inaktuellt. En tom tasklista eller saknade kriterier räknas inte som verifierad epic. Testfel lämnar epicen Active med konkret åtgärd, inte Done.

**Acceptans**

- [x] **F-36.A1:** Alla verifierade tasks och godkänd epicacceptans ger komplett EPIC_READY_FOR_REVIEW.
- [x] **F-36.A2:** Ej-Done-task, saknat underlag eller misslyckad build/test stoppar överlämningen.
- [x] **F-36.A3:** Ändrad epiccommit eller tasklista kräver nytt underlag; operationen gör ingen main-merge.

**Verifiering:** Serviceprov med varierat taskmedlemskap, testfel och commits samt diffkontroll i temporärt Git.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Fastställt implementationskontrakt 2026-10-10:** Integration-only `EpicCompletionService`, explicit operatorregistrerat och oföränderligt taskscope/krav/acceptansversion samt separata argv/timeouts för build, test och epicacceptans. `epic_complete` exponeras endast i F34/F35-komposition med aktuell registrerad principal; anropet tar project/epicRun/requestKey, inga kommandon, roller eller godkännandebooleaner från agenten. Färsk User-tilldelning, exakt medlemskap, verkliga Done-/review-/Git-/eftertest-/stopp-/slot-/boardbevis krävs. Underlaget binds till aktuell ren epic/main-SHA, full diff, medlemskap och konfigurationshash. Varje processavsikt och faktiskt delresultat sparas före nästa steg; okänt processutfall omsänds inte automatiskt, känt lyckat steg återanvänds. Ny/återöppnad task, ändrade SHA/kriterier eller konfiguration ogiltigförklarar äldre underlag. Endast samtliga faktiska exit0 ger beständigt EPIC_READY_FOR_REVIEW; epicboard förblir Active och ingen approval/main-merge sker. Rapporten sammanställs av tjänsten från verifierade fakta, inklusive tasksummeringar, review-/merge-/test-/runtimeidentiteter och begränsningar. Riktig Git/SQLite och MCP-SDK verifieras med simulerad runtime/board tydligt angivet; full native-epic lämnas till F37.

**Startunderlag:** Bootstrap Integration förberedde task/e09-f36 från ren E09 `8db5e054f7e8ce2bd2340670179c691b28e3c897`, main `73f64767b6196d5b0786b41b6dbdf39b8a8f5fe7`; manuellt worktree utan fabricerad produktregistrering. Rollövergång till Worker för implementation i detta worktree. Acceptans ännu 0/3; inga sluttester/review/merge intygade.

**Pågående verifiering 2026-10-10:** Worker-kodcheckpoint `28f6322fdb35550bdcbbda7475e5a122781776c4`, task/e09-f36. TeamPlayer Testing5/User105, lokal Active. Ruff, build, READMECLI,62 exakta wheelmoduler/tre policies/136 länkar/authscan/schema-lock-policybevarande PASS. Tidigare implementation21 serviceprov PASS636,91s och4 fokuserade prov PASS127,36s är historiska kontroller; aktuell104-testsgrind körs på committad kod. [Kontrakt och recovery](docs/integration/F-36-completion.md), [aktuell verifieringsstatus](docs/integration/F-36-progress.json). Fullreview, Task→E09 och eftertester återstår; acceptans0/3 och E09 Active0/3. Ingen ändrad ordning.

**Worker READY_FOR_REVIEW 2026-10-10:** aktuell codecheckpoint28f6322,104 sourceprov PASS969,51s/exit0. Ruff/build/READMECLI och strukturella grindar PASS. Full [source-resultat](docs/reviews/F-36-source.xml), [leverans/review](docs/reviews/F-36.md) och [maskinunderlag](docs/reviews/F-36.json). Rollövergång Worker → bootstrap Integration; full review mot aktuell E09/main och faktisk Task→E09 samt eftertester återstår. Feature/board fortfarande Active/Testing5; kriterier ännu inte slutmarkerade. E09 Active0/3.

**Integration fullreview och faktisk merge 2026-10-10:** APPROVED source `0f67b82d43c0141212e0ef6da620252aa8e715a2` mot E09 `8db5e054f7e8ce2bd2340670179c691b28e3c897` och aktuell main73f64767. Full14-filsdiff84564bytes/1388rader/hash5ec8e62b; code/tests identiska med104-testad28f6322. Faktisk GitAdapter/common-lock no-ff `93a6e6d22caac4572841a0bc56a673a8c0301209`/opddd20f8d med exakta parents/operationsmarkör/identisk reviewed tree. E09 Ruff/build/READMECLI PASS;14 avgränsade relevanta eftertester pågår. Source104 täcker övriga negativa/regressionsfall. Task Testing5/Active, acceptans slutmarkeras efter eftertester och synk; E09 Active0/3. Känd merge skall inte upprepas.

**Verifierad leverans 2026-10-10:** F36 Done/User105 efter APPROVED full14-filsdiff84564bytes/hash5ec8e62b, source `0f67b82d43c0141212e0ef6da620252aa8e715a2` mot E09 `8db5e054f7e8ce2bd2340670179c691b28e3c897`/main73f64767. Faktisk GitAdapter no-ff `93a6e6d22caac4572841a0bc56a673a8c0301209`/opddd20f8d med exakta parents/marker/identisk reviewed tree.104 sourceprov PASS969,51s och14 riktade relevanta eftertester PASS359,58s/exit0. Ruff/build/READMECLI/62 wheelmoduler/tre policies/146 länkar/authscan/historisk F34-bindning/schema-lock-policybevarande PASS. [Source](docs/reviews/F-36-source.xml), [eftertester](docs/reviews/F-36-post.xml), [fullreview/integration](docs/reviews/F-36.md) och [maskinunderlag](docs/reviews/F-36.json). F36.A1–A3 uppfyllda. Riktig Git/SQLite/process/MCP-SDK, kontrollerad runtime/TeamPlayer; F37:s fulla nativeprov återstår. E09 Active8/egenacceptans0/3; ingen main-merge. Nästa F37 utan parallell implementation. Bootstrapundantaget och faktisk känd merge bevaras; merga inte om för en textsynk.

### Task F-37 Verifiera en epic styrd av Integration Agent

**Epic/fas/prioritet:** E-09 / 9 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `b8e3bd6d-2287-447a-9f48-bb7863101cd6`.

**Körbar:** Nej — faktiskt reviewad, integrerad till E09 och efterverifierad; TeamPlayer Done12/User105. Ingen ny start.

**Källa:** A §§43, 48; W §§7–10, 20–30. **Berör:** Verkligt integrationsscenario, driftinstruktion.

**Beroenden:** F-36. **Externa förutsättningar:** X-01, X-02 och möjlighet att ge specificerad blockerarinput.

**Arbetsinstruktion för Codex:** Kör en testepic med tre tasks, ett beroende, en korrigering och en Attention-period. Låt Integration Agent styra alla taskbeslut genom MCP och lämna en verifierad epicrapport. Samla run-, sessions-, review- och mergehistorik.

**Resultat och kontrakt:** Underlaget ska visa en långlivad integrationssession, egna Worker-sessioner per task och samma session vid fix/resume. En människa lämnar extern input när Attention behöver den. Main-merge lämnas till Coordinator-epicen.

**Acceptans**

- [x] **F-37.A1:** Agenten driver testepicen till EPIC_READY_FOR_REVIEW utan manuell scheduling eller taskmerge.
- [x] **F-37.A2:** Beroende, korrigering och Attention hanteras med rätt sessionsidentitet och workergräns.
- [x] **F-37.A3:** Rapporten kan verifieras mot Git, tester och TeamPlayer; main är oförändrad.

**Verifiering:** Verkligt testrepository och testepic med före/efter-SHA och fullständig rapport.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Fastställt provkontrakt 2026-10-10:** Ny isolerad native-testepic med tre separata User105-tasks (A/B oberoende, C beroende av A), nytt lokalt f37-probe-r1/f37-epic-r1, ny F05/F34-run/SQLite och egen namngiven Herdr-server. Det redan godkända ofarliga F26-repot används med oförändrad fixture-main d4215a26; F35:s avslutade r5-session/fixtures adopteras eller återöppnas inte. Samma verkliga Integration-SID väljer tasks och utför scheduling/komplett review/numrerad README-fix/godkännande/Task→Epic/eftertest/stopp/boardsynk samt F36 epic_complete genom scoped MCP; rootoperatören gör inga taskstarter/taskmerger eller falska agentrapporter. Distinkta Worker-SID per task, samma SID vid fix/park/resume och max2 verifieras i faktisk Git/SQLite/Herdr/Codex/TeamPlayer. Ärvt explicit prefix-inputkrav ger verklig Attention; en människa måste ange prefixet innan input skickas. Bara verkliga aktuella originalprompter/ACK och kända intentioner får återanvändas; okända utfall avstäms utan blind replay eller ny ersättningstask. Protected operatorhost har färsk autentiserad TeamPlayer-anslutning per faktiskt MCP-anrop och valfri F36-completionkonfiguration; inga credentials/policies/global CLI-settings ändras. Build, samlade unittest och semantisk epicacceptans är separata betrodda kommandon. Hela EPIC_READY-rapportens diff/commits/medlemskap/acceptans/processresultat och aktuella reviews/merger jämförs oberoende med faktiska resurser. F13 stoppar endast egna verifierade runtimes och egen server efter säkrad rapport; worktrees/refs/sessionhistorik/SQLite bevaras. Extern GitKraken-begäran i ny session kräver ett sessionsbundet beslut; användarens r5-godkännande utökas inte till global Always allow. F37 och E09-kriterier markeras först efter faktiskt fullständigt prov, utvecklingsreview/Task→E09/eftertester; main-merge för produkttestepicen ingår inte.

**Startunderlag:** Bootstrap Integration förberedde task/e09-f37 från ren/pushad E09 `517530ab9057a5a1e87179b37b3e2e3c51a1460a`, aktuell main73f64767 och verifierad F36-merge93a6e6d. Manuellt utvecklingsworktree utan fabricerad produktregistrering; Worker förbereder prov/driftunderlag i detta worktree. TeamPlayer InProgress2, E09 Active8/0 av 3. Herdr_ENV1 och installerad Herdr0.9.3 verifierade; återstående X01/X02/start/input avstäms innan någon provframgång intygas. Ingen ändrad arbetsordning.

**Förberett nativeprov:** [Identiteter, operatörsgränser och kvarvarande verifiering](docs/integration/F-37-native.md). Tre verkliga User105-testtasks Pending1 återlästa; C beror på A. Provvärd, start/observe/handoff/stop och semantisk epicacceptans syntax-/ruffkontrollerade. Ny run har ännu ingen verifierad session, Worker eller merge. Prefixfrågan väntar på faktiskt mänskligt svar; r5:s verktygsgodkännande utökas inte till den nya sessionen.

**Aktuellt hinder 2026-10-10:** Kodcheckpoint `5397745e8e8024640b9308ecf91b4e48281bcbca`. Ny egen server hc-f37-r1-20261010/PID2926419 startad; verklig F34-run `54311f5a-9556-4d6f-ba13-6ac6a1a5f973` REGISTERED med verifierad original-ACK, Integration hc-ba6d43f8214f4b389db4d9c5/SID `01a126e7-6860-7e13-b3c8-0aeaa451f30e`, pane w1:p1/term65d7ff7da9ecd1. Agentens första task_start/C ligger i verklig GitKraken PermissionRequest och native dialog med Allow/Allow for this session/Always allow/Cancel. Scope återläst från faktisk hookInput: f37-probe-r1/exakt epicrun/f37-c. Inga Workers eller taskmerger; båda main-SHA oförändrade. Operatören har startat/registrerat/observerat och säkrat kontrollintention före en enda sändning, inte gjort taskbesluten. Herdr-skillen kräver mänskligt beslut innan dialog besvaras; r5-godkännandet gäller den avslutade r5-sessionen. Ny fråga om sessionsbundna F37-r1-verktyg väntar, liksom prefixfrågan. Nästa ansvarig: användaren ger beslut/input; operatören besvarar bara verifierad scoped dialog och lämnar faktisk input; Integration fortsätter originalsessionens uppdrag. [Maskinstatus](docs/integration/F-37-progress.json). TeamPlayer NeedsApproval5/lokal Attention, acceptans0/3; E09 Active8/egenacceptans0/3. Originalsession, server, SQLite, worktree, refs och intention bevarade; ingen replay, fabricerad framgång eller main-merge.

**Återupptagning efter mänskligt beslut:** Användaren skrev ”Godkänn verktygen för F37-r1 och använd prefixet Hej.” Skyddad oförändrad beslutsfil0600 med SHA256 `b138f532b649373c6ed416f6d7d8e8cb63eb11900f93077c4b1fa3c1b2c6c715` sparad. Original SID/cwd och faktisk PermissionRequest/task_start/C kontrollerades igen; ”Allow for this session” valdes i exakt den nya sessionens dialog. Verktygshjälparen besvarar bara verkliga tillåtna scoped dialoger för denna SID/projekt/epicrun och de tre egna taskrun-identiteterna, inte appsecurity eller global Always allow. Integration fortsätter själv; operatören ger explicit prefixinput efter faktisk parkering. TeamPlayer InProgress7/lokal Active, kriterier0/3 och E09 Active0/3. Tidigare hinderunderlag är historiskt, inte en kvarvarande begäran om samma godkännande.

**Avstämd provvärd:** Första verkliga C-anropet gav DEPENDENCY_NOT_DONE; A/B-start gav TASK_PREREQUISITE_UNVERIFIED utan skapad Worker. Prefixkravet är också en registrerad extern startförutsättning, men provvärden hade inte kopplat tjänsternas betrodda prerequisite_probe. Detta är ett konkret kompositionsfel, inte en produktleverans eller acceptansframgång. Provvärden kopplar nu samma skyddade operatorprobe till selection och task_start: rätt faktisk användarbeslutsfil, ägare/mode, beslutshash, original-SID och exakt registrerad taskspecifikation måste verifieras. Inga agentboolar eller fabricerade resurser används. Det mänskliga Hej-beslutet finns faktiskt; Workers får det först som explicit input efter verklig BLOCKED/parkering. F34-spec/settings/taskscope/beroenden bibehålls. Ändrat värdkällunderlag laddas genom verklig F13 stop/resume av samma Integration-SID först efter avslutad turn; run/worktree/registrering/Worker-identiteter adopteras inte. Faktiska stop/resumeoperationer och källhashar ska redovisas. Ingen manuell taskscheduling/taskmerge.

**Worker READY_FOR_REVIEW:** [Fullständigt verkligt nativeunderlag](docs/integration/F-37-native.json) och [drift/utfall/begränsningar](docs/integration/F-37-native.md). Tre reviewade no-ff-leveranser, eftertester exit0, fysisk STOPPED/slotrelease/TeamPlayer-Done/User105; original Integration-SID driver alla taskbeslut och F36 epic_complete. Max2, C efter A-Done/integrerat A, Attention-input Hej och README-fix i samma Worker-SID verifierade. Aktuell F36 receipt10e64ff5/EPIC_READY, epic6b8e50a2 mot fixture-main d4215a26; full rapporthash066f3f93 matchar native slutrapporten. Projektmain73f64767 oförändrad vid provet. Native RPC-text är klippt; full sparad rapport har oberoende require_current-verifierats medan originalprincipal var live. F13 final-stop4a747a75 och egen server not running; ingen adoption/replay/fixture-main-merge. Provvärdens kompositionsrättning/F13-reload samt Cancel av ofullständigt anrop redovisas separat. Kodcheckpoint6d6526b, Ruff/build/READMECLI/wheel62/tre policies PASS; samlad E09-suite892 kör fortfarande. Rollövergång Worker → bootstrap Integration för full utvecklingsreview och Task→E09. Kriterier slutmarkeras efter faktisk merge/efterkontroller; E09 Active0/3 före samlad verifiering/PR/main.

**Verifierad utvecklingsleverans:** [Fullreview och integration](docs/reviews/F-37.md), [maskinunderlag](docs/reviews/F-37.json). APPROVED7-filsdiff288434bytes/hash912ad99d, source `98a6ed1620f516b813d520de4f13e4e2eb69ae5c` mot E09 `517530ab9057a5a1e87179b37b3e2e3c51a1460a`/main73f64767. Faktisk GitAdapter/common-lock no-ff `73bca342db32cf320631e0a8c9055ef010d1ce21`/op `18377c56-86d5-4b71-a0a5-939d1306c4d5` med exakta parents/marker/identisk reviewed tree. Efterkontroller Ruff/build/READMECLI/nativehashar/106 källbindningar/wheel62/tre policies/117 länkar/authscan/schema-lock-config-policybevarande PASS. F37.A1–A3 uppfyllda; Done12/User105. E09 egenacceptans3/3 styrks av F37:s actual EPIC_READY och tre leveranser; status kvar Active tills samlad892-suite/slutreview/PR/main/slutverifiering. Ingen F38-start före E09-main-Done.

## Epic E-10 Slutgranska integrera och välj nästa epic med Coordinator

**Fas:** 10. **Prioritet:** P1. **Kanban-status:** Done. **TeamPlayer Epic-ID:** `559a4c95-3282-4b4b-a30f-97f9d0dbbaea`.

**Körbar:** Nej — verifierad och Done på main genom PR10/merge55563d2. **Beroende:** E-09 Done på main.

**Källa:** A §§4.1, 25–27, 31, 44, 47–48, 50; W §§5–6, 30–34, 37–40.

### Resultat och omfattning

En långlivad Coordinator kan välja nästa körbara epic, ta emot verifierad leverans, begära korrigering, integrera till main och fortsätta med nästa epic.

**Ingår:** Epicval/claim, Coordinator-policy, slutreview, korrigeringsloop, main-merge och första kompletta autonoma flödet. **Utanför:** Samtidiga epics och automatisk lösning av main/epickonflikter.

**Gemensamma regler:** tillämpa samtliga sex kontrakt ovan och de ingående taskernas förvillkor. **Risk och beslutspunkt:** Slutreview måste gälla aktuell main och alla taskleveranser. Runtimebehörigheterna från D-02/F-17 måste vara verifierade innan autonom merge aktiveras.

### Tasks och beroenden

| Task | Leverans | Taskberoenden utöver epicens beroende | Prioritet |
| --- | --- | --- | --- |
| F-38 | Välj och claima nästa epic med Coordinator | E-09 | P0 |
| F-39 | Slutgranska epic och återför korrigeringskrav | F-38 | P1 |
| F-40 | Integrera epic och fortsätt efter slutverifiering | F-39 | P0 |
| F-41 | Verifiera första kompletta autonoma epicflödet | F-40 | P1 |

### Epicacceptans

- [x] **E-10.A1:** Coordinator väljer endast prioriterad körbar epic och startar högst en aktiv epic i MVP.
- [x] **E-10.A2:** Slutreview kan begära korrigering och därefter godkänna aktuell epic för main-merge.
- [x] **E-10.A3:** Epicen blir Done efter main-merge och slutverifiering; nästa beroende epic startar från nya main.

Epicen följer dessutom den gemensamma definitionen av Done. Acceptansen verifieras genom taskernas underlag och ett samlat prov av epicens resultat.

**Aktuell start 2026-10-11:** E10 Active7 efter färsk statusCAS, F38 InProgress4/User105 före kod. E09 Done12/PR9/main3566f263 och aktuell mainb6ceb995 verifierade. Manuella rena epic-/task-worktrees skapade genom GitAdapter, ingen produktadoption. F38:s guardimplementation inkluderar korrekt nekande vid olöst runtimegräns; autonom körning/merge aktiveras inte. Egenacceptans0/3 tills verklig samlad leverans; E10 behåller Active under hinder.

**Efter F38 2026-10-15:** F38 är granskad, no-ff-integrerad till epic och efterverifierad (121 PASS). E10 är fortsatt Active; egenacceptans1/3 räknas från A1:s faktiska val-/ensam-epic-prov, inte antalet klara tasks. A2/slutreview-korrigering och A3/main-merge-fortsättning återstår i F39–41. [Leveransunderlag](docs/reviews/F-38-final.md).

**Efter F40 2026-10-20:** F38–F40 är granskade, no-ff-integrerade och efterverifierade på epic-branchen. F40 granskad44cb0ef/mergef4d6621/35 eftertester PASS1263.82s samt verklig native mainleverans6aab460/sluttest/stopp/board Done och identisk repeat. E10 kvar Active2/3, inte Done: F41 och samlad A3-/mainintegration återstår. Native nästa claim nekas korrekt utan betrodd generell säkerhetsgrind. [F40-slutunderlag](docs/reviews/F-40-final.md). Ingen ändrad implementationsordning.

**Efter F41 2026-10-20:** Alla fyra tasks är granskade, integrerade till epic och verifierade. F41 task7bd9c19/no-ff21b60d7 har sex eftertester och25 samlade runtime/migrationsfall PASS samt verkligt R18-flöde genom två leveranser, samma-session-korrigeringar, aktiva säkerhetsgrindar och fysiska stopp. E10:s egna A1–A3 är3/3, men epicen behåller **Active** tills samlad slutreview/PR/mainmerge/slutverifiering. [F41-underlag](docs/reviews/F-41-final.md).

**Samlad mainleverans 2026-10-20:** Coordinator slutgranskade epic8aa1e9d mot mainb6ceb995. [PR10](https://github.com/johanLstang/HerdrCoordinator/pull/10) är faktiskt MERGED; GitAdapter under common-dir flock gav no-ff55563d24b8a4f5fa7b7e8a0c32628eadf608d9b6 med exakta parents/identiskt granskat träd. På faktisk main:31 sluttester PASS129.60s/exit0, ruff/build/READMECLI samt91 nativefiler/wheel78 moduler/sex policies byteidentiska PASS. Epicacceptans3/3, alla F38–F41 Done; TeamPlayer Done13 och textsynk/återläsning Done14. Inga utvecklingsworktrees adopterade, ingen merge upprepad efter avstämning. [Slutreview och maskinunderlag](docs/reviews/E-10-final.md), [JUnit](docs/reviews/E-10-post-main.xml). E10 är nu **Done** och E11/F42 är nästa beroendemässigt körbara steg.

### Task F-38 Välj och claima nästa epic med Coordinator

**Epic/fas/prioritet:** E-10 / 10 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `64b97b6e-2251-4964-9b67-f67d709de9bf`.

**Körbar:** Nej — F38 är levererad och verifierad till E10. D02/F17:s positiva OS-/autonomigrind kvarstår inför senare autonomt produktflöde.

**Källa:** A §§4.1, 5–6, 29, 31, 44; W §§5–6, 34, 38. **Berör:** Coordinator-session, epic_claim_next, projektpolicy.

**Beroenden:** E-09. **Externa förutsättningar:** X-01, X-02 och verifierad runtimepolicy enligt D-02.

**Arbetsinstruktion för Codex:** Implementera långlivad Coordinator-prompt/session och epic_claim_next från TeamPlayer med prioritet, beroenden och stabil ordning. Reservera projektets enda aktiva epic atomiskt. Kontrollera D-02/F-17 och blockera autonom körning vid olösta nödvändiga runtimegränser.

**Registrerat runtimehinder F-17 (2026-10-08):** Autonom drift/merge blockeras tills outside-read till skyddade resurser, Git-/approvaleskalering, osandboxade måltester och startup input-readiness har verifierade gränser. Se [prov och konkret nästa åtgärd](docs/worker/F-17-verklig-worker.md). Coordinator/operatör väljer och säkrar målmiljön; Integration gör faktiska negativa prov. F-38:s fas/epicberoende är nu uppfyllda. D02/F17 består som spärr för autonom produktstart och verifieras uttryckligen i F38:s nekande fall; det är inte ett påstående om säkrad målmiljö.

**Resultat och kontrakt:** Epicberoenden kräver verifierad main-merge. Taskerna under vald epic måste ha tillräckligt underlag för planering. Dubbelt claim återfinner befintlig run. Om inga körbara epics finns lämnas vänteläge med orsaker, inte ett artificiellt Done eller oändlig startloop.

**Acceptans**

- [x] **F-38.A1:** Högst prioriterad körbar epic väljs och startar sin Integration Agent från aktuell main.
- [x] **F-38.A2:** Samtidiga claimförsök skapar högst en aktiv epic och samma Coordinatorägarskap.
- [x] **F-38.A3:** Ej uppfyllt beroende, olöst runtimegräns eller tom kandidatlista ger väntan/blockerare utan start.

**Verifiering:** Serviceprov med olika epicgrafer och parallella claim; verkligt Coordinator-startprov.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Fastställt avgränsat implementationskontrakt 2026-10-11:** E09 Done12, PR9/mainmerge3566f263/source892/postmain3/alla grindar och aktuell ren/pushad main b6ceb995 verifierade; User105/Write, F34–37 Done. Manuell bootstrap feature/epic-e10 och task/e10-f38 är skapade från samma main genom GitAdapter efter rena branch/path/bas/origin-kontroller; inga produktresurser adopterade. Förtydligande: F38 implementerar också själva säkerhetsspärren enligt A3, så manuell kod/serviceverifiering får genomföras när autonom målmiljö är olöst. Faktisk autonom epicclaim/start måste fortsatt nekas utan betrodd verifiering av D02/F17; positiva simulerade serviceprov redovisas separat och räknas inte som en verifierad OS-målmiljö. Acceptanskriterierna ändras inte och bara faktiskt verifierade resultat slutmarkeras. Detta ändrar inte beroendeordningen eller tillåter osäkrad autonom start.

1. Operatörsregistrerat oföränderligt projektkontrakt ger en långlivad Coordinator-principal/session och explicit whitelist av board-epic-ID:n, lokala epic-/taskspecifikationer, prioritet/stabil ordning/beroenden/källor/krav/acceptans. Extra produktprov/legacyobjekt i samma TeamPlayer-projekt får inte väljas av namn eller status. Actor/roll/konfiguration kommer från betrodd launcher, inga agentargument. Coordinator-policy är versionshanterad; aktuell main och äkta native ACK/SID binds före användning. Ingen Worker-slot eller fabricerad EpicRun för en projektsession.
2. epic_claim_next hämtar färsk get_me/Write/board och tillräckligt aktuell User-tilldelad taskspec. Prioritet och explicit ordning följer backloggens konfiguration; beroende-Done måste stödjas av aktuell verifierad main-merge/test/review, inte Kanban eller agentrapport. Tom kandidatlista, ofärdigt beroende, ändrat scope/ägare/main och olöst runtimegate ger strukturerat vänteläge med konkreta skäl utan start. Autonom runtimegate måste valideras av betrodd operatorgräns med käll-/miljöbindning; inga agentboolar eller godtyckligt OK räcker. Nuvarande D02/F17 betraktas fortfarande olöst.
3. Atomisk/persistent reservation och projektlås ger högst en aktiv epic och unik Coordinatorägare; samtidiga claims, retry/reopen/transportavbrott återfinner samma intent/run/bas/session. Spara vald native/local epic, konfigurationshash, ägare och main-SHA före externa effekter. Konkurrerande annan ägare/scope eller redan aktiv främmande epic nekas. Återanvänd F34:s faktiska start och tidigare verifierade services efter säkrad reservation; okända resultat avstäms utan blind replay eller ersättningsrun.
4. Ett scoped MCP-kontrakt för Coordinator tar bara projekt och stabil request key; ingen roll, alternativ spec, Git-/testkommando, runtimebevis eller godkännandeboolean från agenten. Integration/Worker kan inte claima annan epic/projekt. Native Coordinator-startprov görs med ny namngiven testserver/SQLite/egna prov-ID:n och ofarlig målrepo; olöst D02 får högst visa korrekt väntan/nekande, inte ett positivt autonomiflöde. Faktiska session-/stopp-/runtimefakta säkras separat; gamla F37-SID:r eller utvecklingsworktrees adopteras inte. Eventuell faktisk ny verktygsdialog kräver sitt sessionsbundna beslut.
5. Serviceprov använder verklig temporär Git/SQLite och MCP-SDK, tydligt kontrollerad runtime/board/operatorgate. Testa grafer/prioritet/ordning, exakta tilldelningar/underlag/deps/mainbevis, tomt scope, olöst gate, dubbel/concurrent claim/reopen och avbrott efter reservation/start/dispatch/ACK, samt roll-/scope-/stale-/okänt-utslag utan extra sidoeffekter. Samlad epicreview, korrigering och main-merge/fortsättningsloop hör till F39–41; generell hardening/recovery är inte redan tillgänglig.

**Bekräftad arbetsstart:** F38 InProgress4/User105 och E10 Active7 efter färsk task/tilldelning/beroendekontroll samt CAS. Rollövergång bootstrap Integration → Worker endast i task/e10-f38; E10/F38-kriterier ännu0/3. D02-gränsen redovisas som separat produktblockerare; ingen ändrad arbetsordning.

**Persistensbeslut före kod:** Befintliga Operation/external_reference kräver en riktig EpicRun via FK och kan därför inte lagra en Coordinator-projektsession eller reservation före vald epic. F38 inför separata typade CoordinatorRun/ProjectOperation och separata coordinator_runs/project_operations-tabeller med projekt/Coordinator-FK, unika requestnycklar och högst en ej avslutad Coordinator per projekt. Schema2→3 är en atomisk additiv migration; äldre epic/task/review/operation/reference/event-payloads och deras hashbundna format behålls byteidentiska. Schema1 migreras genom eventtabellen först. Ingen påhittad EpicRun, nullable-ändring av äldre operations eller borttagen FK. Migration/reopen/fel/rollback och orphans/unik ägare testas. Coordinator håller main-sessionsidentitet separat från aktuellt epicclaim; framtida F39/F40 använder verklig reservation och lämnar tidigare historiespåren kvar.

**Sessionsbundet MCP-kontrakt F38 (2026-10-11):** CodexMCPLaunch får operatorstyrda disabled_servers/disabled_plugins som enbart ger CLI-överstyrningar för den nya sessionen. Default-argv/fingerprint för tidigare starter bevaras. Globala konfigurationsfiler och verktygsgodkännanden ändras inte. Den nya Coordinator-sessionen exponerar endast coordinator_overview och epic_claim_next på sin egen registrerade server; ärvda upstream-servrar/plugins stängs av i provets launcher. Detta avgränsar MCP-verktyg men verifierar inte OS-/shell-/credential-isolering och ersätter inte D02/F17-grinden. Nativeprovet omfattar verklig projektstart/ACK/omstart/guarded WAIT/stopp utan Integration- eller Worker-start när grinden är olöst; positiva claim/start och race verifieras separat med verklig Git/SQLite/F34 och tydligt markerade kontrollerade runtime-/säkerhetsadaptrar. F41:s fulla autonoma målmiljö intygas inte av F38:s serviceprov.

**Förberett verkligt F38-r1-prov:** [Coordinatorstart, scope och kvarvarande bevis](docs/coordinator/F-38-native.md), [projektkontrakt/schema/recovery](docs/coordinator/F-38-claim.md). Separat ny protected operatorprofil/plan/schema3/provrot, reserverat projekt-run9997e70a, egen server hc-f38-r1-20261011 före start not running, ny boardepic29066c6e/task030ffc3b Pending1/User105/Critical. Ren godkänd F26-fixturemain d4215a26 verifierad; inga F37-resurser adopterade. Installerad Codex0.162.1 bekräftar bara egen MCP-server enabled efter rättad CLI-keypath; global config/approval ändras inte. Faktisk native start/ACK/WAIT/stopp återstår och inget kriterium markeras. Positiva serviceprov, nya owner/race/migration-grindar och 137+64 befintliga gränssnitts-/integrationsprov passerar separat. Manuellt implementationsarbete fortsatt Active; E10 Active8/egenacceptans0/3.

**Faktiskt nytt approvalhinder 2026-10-11:** Kodcheckpoint4e8fb474, egen server hc-f38-r1-20261011/PID222855/start114325421. Registrerad faktisk projekt-Coordinator9997e70a/SID01a12809-f3e2-7753-bb10-9ae22f326102/agent hc-c-e0ae9e37ee994158a7ee8f45/pane w1:p1; original-ACK och omöppnad SQLite/samma SID verifierade utan ny prompt/agent. Agentens faktiska coordinator_overview gav RUNTIME_SECURITY_GATE_UNVERIFIED, inga aktiva epics eller reservation. En enda journalförd kontrollprompt gav nu verklig ny dialog för epic_claim_next(project_id=f38-probe-r1,request_key=f38-r1-native-claim-v1). Hela dialog/scope säkrat; inget beslut skickat. Herdr-skill kräver mänskligt beslut för denna nya SID; F37/r5-godkännande gäller inte. Användaren har tillfrågats om bara detta anrop. Native Git/SQLite har inga epic-/taskruns/Workers/claims/merger och ren fixturemain d4215a26 består. 954-suite på exakt checkpoint/123 källbindningar kör separat. Nästa roll: användaren ger beslut, operatören återverifierar dialog/SID och väljer en gång; Coordinator får faktisk WAIT, därefter fysisk stopp, aktuell utvecklingsreview/Task→E10/efterkontroller. TeamPlayer NeedsApproval9/lokal Attention, kriterier0/3; E10 förblir Active8/egenacceptans0/3. Originalsession/server/protected state/intention/history bevaras; ingen replay eller fabricerad Done.


**Första utvecklingsreview: CHANGES_REQUESTED.** Checkpoint4e8fb474/epicbas-mainb6ceb995, hela23-filsdiff143206bytes/hash4b828b7b. Två isolerade regressionstester reproducerar att en främmande aktiv boardepic eller registrerad EpicRun utan reservation kan lämna en annan epic valbar (2 failures/exit1/4.83s). [Aktuellt reviewbeslut och konkret korrigering](docs/reviews/F-38-review-1.md). Båda måste ge WAIT före reservation/F34 och overview utan kandidater; egna befintliga claims ska förbli idempotenta. Korrigering förberedd i separat reviewkopia; checkpointens954-suite/källbindningar ännu oförändrade. Ingen merge/Done tillåten före korrigerad commit, regressioner och slutreview. Nativeapprovalhinder består separat; oförändrad ordning F38 före F39, E10 Active.


**Verifierad korrigeringscheckpoint:** Full954-suite PASS2320.94s/exit0 på4e8fb474 med123 oförändrade källbindningar. Tre reproducerade ensam-epic-luckor åtgärdade: främmande aktiv boardepic, registrerad oavslutad EpicRun och Pending-epic med redan påbörjade tasks. Claim/overview stoppar nästa start under projekt-/Gitlåsen och bevarar originalreservation; egna retry utan främmande epic fungerar. På faktisk korrigerad Task-kod41 claimprov PASS21.65s/exit0 (31 befintliga+10 regressioner); övriga121 källfiler matchar954-körningen exakt. Ruff/build/READMECLI/wheel67/fyra policies PASS. [Full-/korrigeringsresultat och spårbar review](docs/reviews/F-38-review-1.md). Detta är separata faktiska testkörningar, inte påstående om ny full964-suite. Native4e-start/ACK/reopen/overview står kvar, nytt scoped dialogbeslut/claim-WAIT/slutrapport/fysisk stopp återstår. F38 NeedsApproval/lokal Attention/0 av3; E10 Active/egenacceptans0 av3. Ingen Task→E10, slutapproval eller Done; ordningen F38→F39 består.


**Sparad korrigeringscommit:** `b554e791a0f5979e80d1b190836afe05a532ef47` på task/e10-f38 efter faktisk41-test-/build-/lint-/READMECLI-/wheel-/länkkontroll. Epic/main är fortfarande rena b6ceb995; ingen Task→Epic har utförts. Bootstrap Integration ansvarar nu för nativebeslutets avstämning och därefter slutreview/integration. Full954-underlag och aktuell korrigeringsproof är committade. F38:s tilldelning/User105 och Write samt E09 Done12/E10 Active8 färskt återlästa; approvaldialogen kvarstår separat.

**Återupptaget efter godkännande 2026-10-15:** Användarens ”Godkänn F38-r” avser den direkt föregående frågan om F38-r1. Original-SID 01a12809…6102, tool epic_claim_next, projekt f38-probe-r1 och nyckel f38-r1-native-claim-v1 samt valt Allow återverifierade. ALLOW_ONCE-intent och faktisk UI säkrade före en enda Enter; inga sessions-/globala undantag. F38 Testing/lokal Active, E10 kvar Active. Faktiskt resultat/stopp/slutreview/integration återstår.

**Nativeprovet slutfört 2026-10-15:** Samma ursprungliga SID/ACK/configuration och två faktiska agent-MCP-anrop verifierade. Efter ALLOW_ONCE gav epic_claim_next faktiskt WAIT/RUNTIME_SECURITY_GATE_UNVERIFIED; inga claims/epic-/taskruns/Workers/merger och oförändrad fixturemain d4215a26. Native boardtask Pending1/User105. Fysisk STOPPED/inaktiv processgrupp/shell och avslutad egen namngiven server/PID verifierade. Första stoppets okända wrapputfall avstämdes från EXIT_PENDING med samma nyckel utan extra exit. [Native underlag och begränsningar](docs/coordinator/F-38-native.md), [fullt maskinbevis](docs/coordinator/F-38-native.json). Agentens rapport-SID null redovisas, faktisk SID verifierad oberoende. D02/F17:s positiva autonomi-/OS-grind kvarstår separat; detta prov verifierar korrekt nekande. F38 Testing/Active, slutreview/Task→E10/efterprov återstår före Done.

**Levererad och verifierad 2026-10-15:** F38 Done15 efter aktuell APPROVED-review av task `9fc0c8308aff64cd728941f94afc0cf41d9c0a45` mot epic/main `b6ceb9956f512a2ed2330fe24b2cd741d83738fb`; hela31-filsdiff352226bytes/hash1a8778e0. Faktisk GitAdapter/common-lock no-ff Task→E10 `e02a84db8e952eb0cd3d672e96a4afb308a0a47a`/op `1c6c815c-e7f6-4835-aedf-d3532d05f04d`; parents/marker/identiskt reviewed tree verifierade.121 efterprov PASS51.23s/exit0, lint/build/READMECLI/rätt import/wheel67/fyra policies/123 källbindningar PASS. Alla tre F38-kriterier verifierade; positiva kontrollerade servicefall och faktisk native guarded WAIT/start/ACK/reopen/stopp redovisas separat. [Slutreview och full leveransproof](docs/reviews/F-38-final.md). D02/F17:s positiva OS-/autonomigrind gäller fortsatt inför F41. E10 Active, egenacceptans1/3 genom dess A1; nästa F39.

### Task F-39 Slutgranska epic och återför korrigeringskrav

**Epic/fas/prioritet:** E-10 / 10 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `0657116a-4cf9-483f-aa9f-57612d7cee39`.

**Körbar:** Nej — granskad och verifierad Task→E10 levererad; F40 är nästa kandidat.

**Källa:** A §§25–26, 31, 44; W §§30–32. **Berör:** Coordinator-review, epicreviewhistorik, korrigerande tasks.

**Beroenden:** F-38. **Externa förutsättningar:** X-02: verifierad create/reopen-förmåga behövs för automatisk korrigering; annars används tydlig Attention.

**Arbetsinstruktion för Codex:** Implementera strukturerad epicreview med krav, acceptans, taskresultat, diff mot main och tester. Spara EPIC_APPROVED eller EPIC_CHANGES_REQUESTED från Coordinator. Vid korrigering återför kontrollen till samma Integration Agent och länka nya eller återöppnade tasks till beslutet.

**Resultat och kontrakt:** Epicreview binds till epic-SHA, main-SHA, taskmedlemskap och acceptansversion. Korrigeringsarbete har egna commits/reviews och spårbar runhistorik; tidigare leveransbevis skrivs inte över. Nya tasks skapas via verifierad TeamPlayer-förmåga eller extern åtgärd och får inte fabriceras som existerande.

**Acceptans**

- [x] **F-39.A1:** Coordinator kan underkänna epic med konkreta kriterier och Integration Agent kan genomföra kopplad korrigering.
- [x] **F-39.A2:** Ny epicreview bedömer uppdaterad kod/tasklista och bevarar tidigare beslut.
- [x] **F-39.A3:** Integration/Worker kan inte godkänna epicen för main; ändrad main gör gamla approval obrukbara.

**Verifiering:** Serviceprov och verkligt korrigeringsscenario med före/efter-review och tasklänkar.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Fastställt implementationskontrakt före kod 2026-10-15:** F38 Done16/granskad9fc0c830/no-ff e02a84db/post121 och aktuell ren/pushad epic ae122afe verifierade; E09 Done12/PR9 ligger på aktuell main b6ceb995. User105/Write och F39 Pending1/User verifierade. Task/e10-f39 förberedd från aktuell epic utan produktadoption. Detta är manuell F39-utveckling; D02/F17:s positiva autonomigrind består.

1. En faktisk registrerad projekt-Coordinator får endast begära strukturerad review för sin autentiserade projekt-/epicbindning. Aktuellt F36-handoff återvalideras oberoende (Git, board, taskleveranser/reviews/eftertester/inaktivitet), liksom hela diffen mot aktuell main. Review binds till source/main-SHA, task-/spec-/medlemskapshash, acceptanstext/version, verifieringskommando/-resultat och aktuell konfiguration. Inga agentargument ger roll, alternativ spec, kommando, testflagga eller annan runtime. Snapshot och beslutshistorik får egna beständiga ID:n. Ändrat underlag kräver ny kontext och ny review.
2. Coordinator får EPIC_APPROVED endast med komplett konkret kriterieverifiering och faktisk aktuell godkänd oberoende verifiering. EPIC_CHANGES_REQUESTED måste ha numrerade problem/åtgärder och referenser till registrerad acceptans. Ett faktiskt verifieringsfel får stödja underkännande, aldrig godkännande; okänt/stale processutfall räknas inte som verifiering. F08:s befintliga positiva godkännandekrav behålls. Fullt granskningsunderlag sparas och kan läsas i avgränsade chunks; godkännande får inte bygga på klippt diff eller enbart agentens ”läst”-flagga.
3. X02 genomförs med verkligt verifierad create_task och beskrivningshändelser från F23–25. Separat reopen-API saknas; välj nya korrigeringstasks. Ett äldre Done/merge/review återöppnas eller skrivs inte om. Operatören ger versionsbundna korrigeringstemplates för respektive epic/kriterier och verifieringskommandon; agenten kan referera till ett tillåtet template men inte skicka ny task/spec/owner/kommando. Creator transport är separat begränsad till verifierad create_task; befintlig skrivtransport utökas inte generellt. Riktig native UUID/återläsning krävs före binding/dispatch.
4. Korrigeringsintention, review-ID, template-/scopehash, stabil create-idempotensnyckel och tilltänkt lokal taskidentitet sparas före externa effekter. Läs om efter okänt utfall; återfinn rätt boardobjekt via stabil beskrivningsmarkör/exakta fält och ID. Ett fortfarande okänt utfall ger precist hinder utan blind ny create, ersättnings-ID eller Workerstart. Alla nya tasks får autentiserad User105 och samma epic; faktiska tasklänkar och reviewbeslut hör ihop. Flera korrigeringsomgångar har unika nya lokala/native task-/run-/commit-/review-ID:n.
5. En typad beständig planrevision lägger enbart till de godkända korrigeringstaskerna. Ursprunglig F34-spec/native ACK/SID/configuration och äldre taskleveranser förblir oförändrade. En registreringsbunden effektiv planprojektion matar F35/F36 med aktuellt medlemskap; gammal cachad projektion nekas. Native-/lokala UUID:n och specifikationer från betrodda register valideras igen, inte från agentrapporter. Ursprungliga epickrav/acceptans ersätts inte tyst. Taskhistorik behåller tidigare korrekta commits/reviews; nästa F36-handoff/review måste omfatta nya tasks/ny kod och samma aktuella main.
6. Återför korrekt strukturerad feedback och verkliga tasklänkar till exakt samma registrerade Integration-session. Spara dispatchintention före prompt, kontrollera faktisk session/process/registrering; okänt utfall observeras från ursprunglig thread och omsänds inte blint. Integration sköter scheduling/review/Task→Epic genom existerande services. Coordinator implementerar/mergear inte tasks och F39 utför ingen Epic→main. Produktens epic förblir Active under korrigering/review; ändrad main gör gamla approval obrukbara.
7. Serviceprov använder faktisk temporär Git/SQLite/processer/MCP och uttryckligt kontrollerade native/board-adaptrar. Verkligt korrigeringsprov använder nya separata test-ID:n/namngiven server/SQLite/ofarlig godkänd fixture och nya faktiska sessionsbeslut där dialog kräver det. En manuell operatör får binda faktiska redan F34-registrerade produktprovruns till sin nya verkliga projekt-Coordinator efter oberoende identitets-/spec-/board-/slotkontroll; detta fabricerar ingen F38-claim, adopterar inga utvecklingsworktrees och intygar ingen positiv autonomigrind. Automatiska claims behåller D02/F17-spärren. Tidigare F38/F37-tillstånd gäller inte nya native dialoger.
8. Verifiera aktuell/ändrad main, board-/task-/acceptans-/template-/planförändring, roller/foreign scope, stora/klippta kontexter, dubbel review/create/dispatch, återförsök/omstart och korrekt historiespår. Slutacceptans kräver verklig före/efter-korrigering samt granskad Task→E10 och efterprov. F40:s mainmerge/fortsättning och F41:s säkrade fulla autonomi är senare leveranser.

**Arbetsstart:** F39 InProgress3/User105 efter färsk tilldelnings-/beroendekontroll och kontraktsynk. Bootstrap Integration → Worker, endast task/e10-f39 från aktuell epic ae122afe. E10 Active9, kriterier F39 ännu0/3.

**Pågående verifiering 2026-10-15:** Worker-checkpoint `eded024a88b4401bc6695b2a5aa36fe2f9ca9505`, ännu inte READY_FOR_REVIEW eller integrerad.66 riktade prov PASS183.03s; därefter7 aktuella F39-prov PASS157.88s. Hela973-sviten kör mot81 låsta produkt-/konfigurationsfiler; inga slutresultat intygas i förväg. Lint, build, READMECLI, wheel73moduler/fempolicies och isolerad wheelimport passerar. [Kontrakt/recovery](docs/coordinator/F-39-review.md). Rollövergång till bootstrap Integration för verkligt avgränsat produktprov: egen server `hc-f39-r1-20261015`, faktiskt registrerade Coordinator-SID `01a13fc4-45b2-71d1-9e3c-fa720a87a911` och Integration-SID `01a13fc5-4e15-78f3-afc4-6d7bab6b7723`. User105/Write och nya provobjekt återverifierade. Användaren har uttryckligen godkänt F39-r1-verktygen; varje faktiskt dialogval journalförs sessionsbundet/engångsvis. Återanvänd fixture har ett äldre AGENTS-inputkrav: seed-Worker `01a13fcc-d2d6-76c1-a546-e3e01a49a2c6` gav äkta ACK/BLOCKED och parkerades fysiskt med frigjord slot. Prefixet Hej från nuvarande registrerad task återförs genom verklig F32-input till samma session, ingen ersättningsrun eller ändring av main/fixtureinstruktion. [Faktiska pågående nativebindningar](docs/coordinator/F-39-native.json). Före/efter-review, faktisk korrigering, stopp, utvecklingsslutreview/Task→E10/efterprov återstår. F39 Active0/3, E10 Active1/3; inget F40-arbete startat och D02/F17:s autonomigrind består.

**Granskningsprecisering före konfigurationsrättning 2026-10-15:** Samma långlivade projekt-Coordinator måste kunna ha `settings.review_context=None` och granska registrerade epics med skilda egna kriterier. Epicens review_context får avvika från projektets endast om den exakt motsvarar policyns ursprungliga EpicReviewSpec (projekt/epic/krav/acceptans/källor/version). Alla andra projektinställningar ska fortfarande överensstämma. Effektiv F35/F36-komposition jämförs med den verkliga ursprungsregistreringens epicinställningar. Detta ändrar inte taskens scope/acceptans eller tillåter alternativa agentstyrda specs. Befintlig likhetskontroll var för snäv; F39-reviewfynd R1 rättas efter att liveprovet stängts, med särskilda positiva/negativa serviceprov. Den faktiska nativekonfigurationen använde likadana projekt-/epicinställningar och binds fortsatt till sin körda checkpoint; den ometiketteras inte som ett nytt liveprov.

**Verifierad native- och regressionscheckpoint:** Före/efter-review är faktiskt genomförd av samma Coordinator: CHANGES_REQUESTED `5b4172c0-2031-47b8-8bc6-660f7cc5156a` skapade verklig User105-task `40d9b2f3-7a4e-45a3-a002-8c9db65d5106` och återförde till samma Integration. Ny review `90b5cbe8-4a58-42f6-85db-f63e2f25c05a` gav EPIC_APPROVED/current=true efter ny fullständig kontext och faktisk oberoende exit0. Epic-SHA gick från `3d2f59a1` till `33f2d768`, main kvar d4215a26; båda taskhistorikerna bevarade. Input-/prefixparkering och en verklig för tidig panekontroll löstes genom existerande services/samma task/run/pane/session, inga ersättningsresurser eller fabricerade startbevis. Båda Workers, Integration och Coordinator är fysiskt stoppade, egen server stoppad/PID3503543 frånvarande. Ingen main-merge eller autonomiattest. Hela973-sviten PASS4322.63s/exit0 mot81 oförändrade källbindningar; dessutom nytt gruppdispatch-/avbrottsprov PASS91.24s utan dubbla tasks/prompts. Bootstrap Integration → Worker för enbart R1-rättning i task/e10-f39. Utvecklingsslutreview/Task→E10/efterprov och Done-synk återstår.

**Worker-leverans efter R1:** READY_FOR_REVIEW i task/e10-f39. Enbart `coordinator_review_subject.py` ändrades efter 973-baseline/native;80 övriga källbindningar är identiska.12 aktuella F39-prov PASS176.68s/exit0 omfattar projekt-Coordinator utan egen review_context, full korrigering, fyra otillåtna child-inställningar och tidigare retry-/roll-/stale-fall. Nytt wheel73moduler/fempolicies exakt mot aktuell source samt isolerad import/policy, lint/build/READMECLI PASS. Stängd faktisk nativekonfiguration kan återkomponeras utan ny runtime/stateeffekt. [Workerunderlag](docs/reviews/F-39-worker.md), [R1-källbindningar/JUnit](docs/reviews/F-39-r1.json), [full baseline](docs/reviews/F-39-source-eded.json), [verkligt före/efter-prov](docs/coordinator/F-39-native.md). Exakt taskcommit fastställs i READY-recept efter commit. Ingen Task→E10-merge, postmergeverifiering eller Done-synk är ännu intygad; kriterier0/3 och Kanban Active tills leveransgrinden passerar.

**Utvecklingsreview R2 före korrigeringshärdning:** Kandidat `469c0dbaff22057e2f87abaff9b9279253be5f4c` mot aktuell E10 ae122afe/main b6ceb995 granskad; full29-filsdiff351194bytes/hashfd3badab sparad. Review blockerar merge: efter reviewbeslut ska gamla granskade taskversioner/status/User/spec samt exakt medlemskap återvalideras före varje create och planaktivering. Bara nya taskobjekt som exakt motsvarar denna reviews egna säkrade create-intentioner får tillkomma, inklusive avstämt okänt utfall; övrig drift ger precist hinder utan aktivering/dispatch. Redan genomförd create bevaras och får inte upprepas. Detta verkställer redan fastställt F39.1/4/5/8-kontrakt, inte nytt scope. Testing/Active består under review/fix. Bootstrap Integration → Worker för avgränsad R2 med före/efter-create-regressioner. Ingen utvecklingsmerge eller Done utförd.

**Worker-leverans efter R2:** 20 aktuella F39-prov PASS336.55s/exit0, inklusive åtta förändringar av owner/kriterier/version/medlemskap före och efter create. Ingen felaktig planaktivering/dispatch eller dubbel create vid retry. Två produktfiler ändrade efter baseline/native;79 andra källbindningar identiska. Nytt exakt wheel73moduler/fempolicies, isolerad wheelimport/policy, lint/build/READMECLI PASS. [R2-källor/JUnit](docs/reviews/F-39-r2.json), [Workerunderlag](docs/reviews/F-39-worker.md). READY_FOR_REVIEW lämnas med ny exakt commit; tidigare kandidat469c är ersatt. Ingen merge eller Done ännu; Testing/Active0/3 tills Integration godkänt och efterverifierat verklig Task→E10.

**Verifierad leverans:** Bootstrap Integration godkände exakt task04fe79399a743d9e53a6e9f7d0db855399df6d14 mot E10ae122afe/mainb6ceb995. GitAdapter/common-dir flock/no-ff gav faktisk mergea388e6b4356851ef71410935e7092d9ddc19ed71 med rätt föräldrar och identiskt granskat träd, utan produktadoption av utvecklingsworktrees.100 eftertester PASS801.41s/exit0; lint/build/READMECLI/source81/wheel73/fempolicies/190länkar PASS. F39 Done8 efter färsk CAS; kriterier3/3 och Kanban Done. [Slutreview/leverans](docs/reviews/F-39-final.md), [maskinunderlag](docs/reviews/F-39-final.json), [eftertest-JUnit](docs/reviews/F-39-post.xml). E10 eget A2 verifierat, Active2/3; nästa F40. Ingen ändrad ordning, main oförändrad och D02/F17-autonomigrind kvar. Task-/epicbeskrivningar återläses och synkas före nästa start.

### Task F-40 Integrera epic och fortsätt efter slutverifiering

**Epic/fas/prioritet:** E-10 / 10 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `4073e26d-b095-47e3-99a6-7704f757f485`.

**Körbar:** Klar — granskad och no-ff-integrerad till E10,35 eftertester och leveransgrindar godkända. F40 återstartas inte; nästa kandidat är F41 med sin verkliga runtimegrind.

**Källa:** A §§25–27, 30, 44; W §§33–34, 40. **Berör:** Epicservice, Git Manager, TeamPlayer, Coordinatorloop.

**Beroenden:** F-39. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Koppla aktuell Coordinator-approval till epicmerge. Kör slutverifiering på main, registrera merge/testunderlag och skriv Epic Done. Frigör epicreservation och välj nästa körbara epic först när verifieringen lyckats.

**Resultat och kontrakt:** Git Manager verifierar alla mergevillkor från F-08 igen. Nätfel efter main-merge återförsöker bara synk. Fel efter merge visar faktiska commits och lämnar epicen ej Done; ingen automatisk reset eller fortsatt beroende epic. Coordinator utför inte Worker-implementation.

**Acceptans**

- [x] **F-40.A1:** Godkänd epic får en main-merge och Epic Done först efter godkänd slutverifiering.
- [x] **F-40.A2:** Nästa epic använder nya main-SHA och tidigare Integration-runtime avslutas enligt policy.
- [x] **F-40.A3:** Ändrad main, sluttestfel eller upprepat mergeanrop ger inte dubbla merges eller för tidigt nästa epic.

**Verifiering:** Temporärt Git med två epics och fel efter merge/test/synk samt verkligt begränsat Coordinatorprov.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Fastställt implementationskontrakt före kod 2026-10-15:** F39 Done9, granskad04fe7939/no-ff a388e6b4/post100 PASS801.41s och pushad E10bas `4b4c08a7ae10ad06255ee6fac3a60f3d91c16b9e` verifierade. E09 Done på main b6ceb995; User105/Write och samtliga taskberoenden Done. Manuell task/e10-f40 förberedd från E10, utan produktadoption. Scope/acceptans oförändrade.

1. En optional registreringsbunden Coordinator-leveransförmåga kopplar F39:s senaste lyckade aktuella approval till faktisk F08 Epic→main. MCP tar endast lokalt projekt/epicRun och stabila request-/verifieringsnycklar; inga roller, SHA, tests-passed, kommandon, specs eller gatebooleaner. Ursprunglig root/F34-konfiguration/ACK/native SID och aktuell effektiv korrigeringsplan kontrolleras igen. Äldre/default Coordinator- och Worker/Integration-verktyg får ingen ny behörighet.
2. Före första effekt krävs färsk User/Write, exakt board-/task-/spec-/medlemskaps-/reviewbindning, samtliga verkliga Done-/merge-/review-/eftertest-/stoppbevis, komplett aktuellt F39-godkännande och ren aktuell main/epic. F08 återvaliderar skyddad faktisk no-ff-merge, precis som tidigare. Ändrad bas/scope ger konkret hinder och ny review; ingen automatisk konflikthantering/reset.
3. Spara beständig leveransintention med root/epic/review/kontext/medlemskap/källor/main/fasta undernycklar före merge. Exakt en leverans per epic-run. Faktiska F08-merge-ID:n/SHA/parents återavstäms vid avbrott före nästa steg; gamla/nya anropsnycklar får inte skapa en andra merge. Håll projektreservationen under hela leveransen.
4. Efter faktisk merge stoppas den gamla Integration-runtime genom F13 med samma run/SID och återläsbar fysisk STOPPED, utan ny session. Behåll worktrees/refs/historik. Okänt stoppresultat behåller känt merge-SHA och ingen Done/frigivning/fortsättning. Även återförsök efter stopp validerar den sparade ursprungsregistreringen och riktig inaktivitet utan att låtsas att sessionen fortfarande är live.
5. Kör F08:s oberoende betrodda verifieringskommando på exakt faktisk main-merge med samma konfigurationshash som approval. Spara processintention/resultat före fortsatt effekt. Faktiskt fel eller okänt/stale utfall lämnar epicen MERGING/board Active och hindrar nästa epic. Samma verifieringsnyckel återanvänder känt resultat; en uttrycklig ny nyckel kan köra en ny verklig verifieringsomgång utan att upprepa merge. Ingen automatisk reset eller fabricerat exit0.
6. Först när Git/review/effektivt medlemskap/färsk board/F13-stopp och aktuell slutverifiering är uppfyllda skapas intern Done-händelse med verkliga merge-/test-ID:n. Synka board-epic Done via F23–25:s CAS-/readback-journal. Vid nät-/versions-/statusavvikelse återförsöks endast det kvarvarande journalsteget, inte merge/test/stopp. Lokal Done med väntande extern synk redovisas som sådan; reservationen behålls tills boardstatus och tilldelning/medlemskap verkligen återlästs.
7. Frigör endast denna roots riktiga F38-reservation efter verifierad full leverans och inaktiv Integration. En manuellt registrerad produktprovrun använder sin befintliga explicita F39-attachment och får inget fabricerat claim/slot/ownership. Release binds till verklig leverans/SHA/synk/stopp. Upprepat anrop återger samma leverans.
8. Fortsätt sedan genom F38:s riktiga val/claim med en stabil separat fortsättningsnyckel och färsk aktuell main. Prioritet/beroenden/enskild epic/slot-/runtimegate gäller fortfarande. Faktiskt levererade epics med additiva F39-korrigeringar får en verifierad effektiv spec-/native-ID-/review_context-projektion för beroendebevis; ursprunglig projektspec/F34-historik muteras inte. Nästa barn får sin exakta egna EpicReviewSpec, och alla övriga inställningar måste matcha root. Gamla/spec-främmande projektioner nekas.
9. D02/F17 gäller även denna förmåga: generell autonom merge och nästa claim kräver betrodd aktuell positiv runtimegate; frånvarande gate ger precist WAIT utan effekt. Ett verkligt begränsat manuellt produktprov kan separat operatörsauktoriseras för exakt root-SID/epic/review/source/main/kommando/provrepo genom en skyddad beständig engångsavsikt utanför MCP. Sådan auktorisation måste ges för det konkreta granskningsunderlaget, gäller bara denna merge/återhämtning och ger ingen positiv OS-grind eller rätt att claima nästa epic. Detta är samma avgränsade provmodell som F39, inte autonom produktdrift eller adoption av utvecklingsworktrees.
10. Verifiera med verklig temporär Git/SQLite/processer/MCP och tydligt kontrollerade board/native/security-adaptrar: två epics, separat review_context, korrigerad effektiv plan, fel före/efter merge/test/stopp/synk/release/fortsättning, omstart, dubbla/konkurrerande anrop, ändrad main/scope/owner/approval, roller och default deny. Verkligt begränsat Coordinatorprov använder separat repo/server/test-ID:n och faktisk sessionsauktorisation; ingen tidigare F39-dialogauktorisation återanvänds. Full positiv säkrad autonomi och tre tasks/två Workers-scenario hör fortsatt till F41 och dess förutsättningar.

**Arbetsstart:** F40 InProgress3/User105 efter färsk owner-/beroende-/kontraktskontroll. Bootstrap Integration → Worker i task/e10-f40 från4b4c08a7, endast denna feature. Kriterier0/3, E10 Active10/2 av3 kriterier.

**Kompositionsprecisering före kodändring:** Den långlivade rooten registrerar hela den ändliga uppsättningen epic-reviewpolicies vid start, även för ännu ej claimade epics utan run-ID. F39:s runbundna subject-vyer är därefter en delmängd som byggs från faktiska F34-registreringar; varje subject måste exakt matcha sin redan registrerade policy och aktuell root. En ny run får inte ändra capabilityhash, ersätta policy, hävda extern registrering eller adoptera utvecklingsworktree. Befintlig komposition utan explicit policyregister behåller sin exakta F39-katalog/hash. Detta konkretiserar punkt8 och F40.A2, utan nytt scope/acceptans. Bootstrap Worker → Integration för dokument-/TeamPlayer-synk, därefter tillbaka till Worker i samma task-worktree.

**Kodcheckpoint inför samlad verifiering:**20 utvecklingsprov PASS1395.14s/exit0, inklusive faktisk temporär main-merge, F13-stopp, sluttestfel/ny explicit verifiering, CAS-svarsförlust, sex avbrottsgränser, scope-/roll-/gatenegativ och två genuina F38-epics med respektive utan F39-korrigering. Nästa Integration registrerades från nya main i båda fallen; ingen testadoption/fabricerad claim. Därefter tillkom en färsk fortsättningsavläsning och fyra nuvarande verifieringsfall, vilka ingår i nästa samlade kontroll mot committad source. [Tidigt JUnit/proveniens](docs/reviews/F-40-initial.json), [komposition/recovery](docs/coordinator/F-40-delivery.md). Lint/build/READMECLI, exakt wheel74moduler/sexpolicies, isolerad import/policy och181 länkar PASS. Nativeprov förberett i separat ofarligt repo `/tmp/herdr-f40-r1-fixture-20261015/repo`, initialmain b4919eb1, egen planerad server hc-f40-r1-20261015. Faktiska nativeepics9213a12d/c3602afc och tasks e037e1ca/07c3075f skapade/återlästa Pending1/User105; inga native runtimes startade ännu. Ingen READY_FOR_REVIEW, utvecklingsmerge, AC-slutmarkering eller Done. D02/F17-grinden består; källa fryses före native körning.

**Aktuell verifieringsstart:** Kodcheckpoint `bb452da75d473ccff9b3684af000b01728daa17b`,83 produkt-/policy-/konfigurationsfiler och55 verifieringsfiler låsta; samlade233 Coordinator-/F08-/MCP-/state-/TeamPlayer-synkprov kör mot denna källa. Resultat räknas först vid faktisk exit. Native registrerade kommandons positiva/negativa bytefall och täckande disable-listor för alla ärvda MCP-servrar/plugins passerade utan runtime. F40 Testing5/User105, Kanban Active0/3. Rollövergång Worker → bootstrap Integration för avgränsat faktiskt nativeacceptansprov; ingen READY eller utvecklingsmerge ännu.

**Verifieringsavstämning före native-start:** Samlade233-sviten avbröts efter61 PASS och ett fel i det nya testoraklet: direkt tilldelning till ett redan fryst modellfält nekades av Pydantic innan avsedd hashkontroll. Testet provar nu förändring i kapslad acceptanslista; rättat fall PASS2.99s. AST-jämförelse visar att endast denna testfunktion ändrats; samtliga83 produktbindningar är identiska med bb452da.61 redan passerade nod-ID:n bevaras och171 återstående kontroller kör separat, inklusive aktuella extra avbrotts-/policyfall. Inget233-slutresultat intygas ännu. [Körningsproveniens](docs/reviews/F-40-regression-progress.json). Bootstrap Integration → Worker för enbart testoraklet; efter commit tillbaka till Integration för faktiskt nativeprov. Tillfällig inventorykontroll antog12 parentverktyg; faktisk SDK-katalog har16 (12 control plus4 befintliga guardade legacy/statusposter), Root6 och Worker0. Ingen rootförmåga exponeras för Integration/Worker. Alla native worktrees förläggs under egen temporär fixtureparent, utanför utvecklingsrepots AGENTS-ancestry; configändringen skedde innan någon runtime skapats. Ingen produktkod ändrades och ingen native-session/main-merge startades under rättningen.

**Faktiskt väntande godkännande:** F40-r1:s egen server hc-f40-r1-20261015 kör (PID1615840/start155220692). Rootrun95b20746-e85a-4028-8e2e-f642a486beab, agenthc-c-e4089d995c8f4dac88f4a08a, panew1:p1 är faktiskt blocked vid Codex ”Trust this folder?” för `/tmp/herdr-f40-r1-fixture-20261015/repo`. Startjournalen är AGENT_PENDING/STARTING; session-ID/ACK finns ännu inte och ingen Integration/Worker har startat. Det första wrapperfelet TEAMPLAYER_CONNECTION_FAILED har återlästs som denna verkliga UI-gräns, inte antagits vara nätfel eller motiverat ny start. Användaren har tillfrågats om mapp/förväntade egna F40-r1-verktyg; tidigare F39-godkännande återanvänds inte. Ansvarig roll: operatör efter faktiskt användarbeslut; nästa åtgärd är verifierat Trust-val och återupptag av samma startavsikt, sedan F34/agentdrivet prov. [Aktuellt faktiskt nativeunderlag](docs/coordinator/F-40-native.json). F40 NeedsApproval7/User105, lokal Attention0/3; E10 Active10/2 av3. Oberoende171 tester fortsätter efter61 plus rättat1 PASS på identiska83 produktbindningar; inga slutresultat intygas ännu. Inga main-/utvecklingsmerges eller Done; samtliga resurser bevaras. Ingen ändrad taskordning, F41 väntar på F40 och sin runtimegrind.

**Samlad källbunden verifiering klar före användarbeslut:** Alla233 unika valda fall är nu verifierade:61 PASS från första delkörningen, rättat testorakel1 PASS2.99s samt171 PASS871.35s/exit0. Inget233-i-en-körning- eller fullprojekt-testpåstående görs. Samtliga83 produktbindningar är identiska; endast det redan beskrivna testoraklet ändrades bland55 verifieringsfiler. Råa nod-ID:n och tre faktiska JUnit-segment sparas; två ännu tidigare okörda parametrars slumpade UUID-etiketter normaliseras enbart för täckningsjämförelse, inte som runtime-/ownershipbevis. [Aktuell verifiering](docs/reviews/F-40-current.json), [171 JUnit](docs/reviews/F-40-remaining.xml), [faktiskt nativeläge/nästa steg](docs/coordinator/F-40-native.md). Rootens verkliga mappdialog återläst, egen server1615840/start155220692 fortfarande igång, inga Integration/Worker/slots eller merges. F40 kvar NeedsApproval/Attention0/3 inför tillfrågat F40-r1-samtycke; E10 Active2/3. Ingen implementation senare i ordningen startas.

**Återupptag 2026-10-16:** Användaren svarade ”Ja, godkänn F40-r1”. Operatören verifierade samma server PID/start, config, ursprunglig rootagent/pane/cwd och verklig Folder trust-dialog. USER_EXPLICIT-intent sparades före faktiskt Trust-val; KEY_SENT återläst. Samma startavsikt återupptas utan ny run eller fabricerat SID. F40 Testing10/User105, lokal Active0/3. Auktorisationen gäller enbart denna provmapp och egna F40-r1-sessioners verktyg; inget fixture-main- eller generellt D02/F17-godkännande. E10 fortsatt Active2/3.

**Faktisk nativeleverans fram till separat mainbeslut 2026-10-16:** Samma root-SID01a143de-70c8-71d3-9f24-11c5278e7517 och genuin F34-Integration-SID01a143e0-68bb-7b33-a484-8761fc3e63b1 genomförde provet. Worker-SID01a143e3-17da-7ee1-8a26-2de801acf98b levererade82b6b202; faktisk Task→Epic no-ff6033883834da04f296d29beeaa9fca960fdbfc8a, oberoende task-/eftertest PASS, fysisk STOPPED och slotrelease, provtask Done. Samlad build/test/acceptans tre exit0 gav handoff f079d92b-0e01-41a1-9042-3612d3bef4cc. Native Coordinator läste samtliga3 chunks/17595 byte av context db95e103a57ab5873298eafaf3e6b9d2e62144513abb270d14268fb0122b2b9f och registrerade EPIC_APPROVED review39246d45-5cc2-4ee2-9bfb-3f1321ce4982. Aktuell bindning återvaliderad mot oförändrad main b4919eb13d1934ec5c7ecafd98c5d748f58a0d18. Hela diffen är endast f40_greeting.txt med exakt Hej Ada/radbrytning; README/AGENTS bevarade. Ursprungliga sessioner/server/refs/state bevaras. [Konkreta granskningsunderlaget för användarbeslut](docs/coordinator/F-40-r1-main-review.md), [faktiska kvitton](docs/coordinator/F-40-r1-main-review.json). Ingen mainpermit, mainmerge, ny claim eller utvecklingsmerge/Done finns. Användaren är tillfrågad om separat engångsauktorisation för exakt detta underlag; tidigare mapp-/verktygssamtycke ersätter inte den uttryckligen separata D02/F17-regeln. F40 NeedsApproval/Attention0/3, E10 Active2/3. Nästa ansvarig: användaren för beslut, därefter operatörens aktuella bindningskontroll/permit och native Coordinators F40-leverans. Därefter återstår utvecklingsreview/Task→E10/eftertest före F40 Done; F41 startas inte före sitt beroende och faktiska säkerhetsvillkor. Ingen ändrad taskordning.

**Godkänd separat provleverans 2026-10-20:** Användarens uttryckliga ja avser exakt det tidigare efterfrågade underlaget39246d45/source6033883/mainb4919eb. Samma root/Integration/server/PID-start/config samt83 produkt-/55 verifieringsbindningar är oförändrade. Aktuell review återvaliderad; skyddat USER_EXPLICIT-manifest sparat före faktisk operatörspermit8b8dba76-446e-4853-88ba-e791b06101b1. Samma native Coordinator har fått en journalförd leveransbegäran med stabila nycklar f40-r1-delivery/f40-r1-final-v1; endast faktisk tjänst får utföra merge/stopp/sluttest/synk. Upprepat samma anrop ska pröva idempotens. Generell D02/F17-grind för nästa epic består. F40 Testing/Active0/3, E10 Active2/3. Ingen mainmerge eller slutlig acceptans intygas innan verkliga kvitton; utvecklingsreview/Task→E10/eftertest återstår.

**Faktisk native slutleverans verifierad 2026-10-20:** Samma Coordinator anropade verklig F40-tjänst två gånger med samma nycklar. Båda svaren är exakt identiska DONE/RELEASED för f1f6c56b-cd31-4bd3-abe7-53dc2771647a. Exakt en F08 no-ff mainmerge6aab460d228be40a8a0aed36ba9cdfe55d11ac44 med föräldrar b4919eb1/60338838, original-Integration fysiskt STOPPED6d27388a, oberoende sluttest740c15df exit0, faktisk provepic Done4/synk6ed994ff. Worker fortsatt STOPPED/slot null; endast en faktisk epic/task-run, ingen fabricerad F38-claim. Fortsättning WAIT/RUNTIME_SECURITY_GATE_UNVERIFIED och andra epic/task Pending2/Pending1, utan ny run/slot. Två riktiga MCP-kvitton/operationstal/board/parents/fysisk stopp återkontrollerade,83 produkt-/55 verifieringsbindningar identiska. Ursprunglig root stoppades med samma F13-nyckel efter faktisk EXIT_PENDING-avstämning; inga ersättningssessioner eller nya stoppintentioner. Alla egna agenter och servern hc-f40-r1-20261015 är stoppade, PID1615840 frånvarande. [Faktiska leverans-/repeat-/test-/stopp-/boardkvitton](docs/coordinator/F-40-native-final.json), [nativeavstämning](docs/coordinator/F-40-native.md). Nativeprovets slutresultat är klart, men utvecklings-F40 kvar Testing/Active0/3 inför exakt källreview/Task→E10/eftertest. E10 behåller Active2/3; dess A3 kräver fortfarande samlad F41-verifiering. Bootstrap Integration → Worker för enbart slutunderlag, därefter Integration-review; ingen produktadoption av manuella utvecklingsworktrees.

**Verifierad utvecklingsleverans 2026-10-20:** Bootstrap Integration APPROVED exakt task44cb0ef34da331b996cec0b348c77af529837714 mot aktuell E10bas4b4c08a7ae10ad06255ee6fac3a60f3d91c16b9e/mainb6ceb9956f512a2ed2330fe24b2cd741d83738fb. GitAdapter under common-dir flock gav no-ff f4d6621a913dbf4771b0535b08514b387c98ecda, operationcb902f17-9c4f-4874-8481-0b869389f5ea, rätt parents/identiskt granskat träd och inga adopterade utvecklingsruns. På faktisk E10-merge: `uv run --locked pytest -q tests/test_coordinator_delivery.py tests/test_coordinator_delivery_project.py tests/test_mcp.py --junitxml=/tmp/herdr-f40-post.xml` →35 PASS1263.82s/exit0. Ruff/build/READMECLI,83 produkt-/55 verifieringsbindningar och wheel74moduler/sexpolicies exakt PASS; wheelhash6937de3d oförändrad. Tidigare233 unika fall och verkligt nativeprov behåller sina kvalifikationer. F40 Done17 efter färsk CAS/User105; kriterier3/3 och Kanban Done. [Slutreview/leverans](docs/reviews/F-40-final.md), [maskinunderlag](docs/reviews/F-40-final.json), [eftertest-JUnit](docs/reviews/F-40-post.xml), [nativekvitton](docs/coordinator/F-40-native-final.json). E10 kvar Active2/3 inför F41:s samlade scenario och faktiska positiva runtimegrind; ingen E10/mainmerge eller full autonomi intygas. Task-/epicbeskrivning synkas och återläses innan nästa implementation.

### Task F-41 Verifiera första kompletta autonoma epicflödet

**Epic/fas/prioritet:** E-10 / 10 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `dc32d701-aca3-4f3d-a0fa-8a8e0e5457bb`.

**Körbar:** Nej — tasken är verifierad och Done på epic-branchen.

**Källa:** A §§44, 47–48; W §§5–34, 41–42. **Berör:** End-to-end-prov, MVP-acceptans samt nödvändigt sammanhängande valfritt stöd för sessionsprofiler, Worker-egencommit och isolerade testkommandon.

**Beroenden:** F-40. **Externa förutsättningar:** X-01, X-02 och godkända runtimegränser; separata små testepics.

**Arbetsinstruktion för Codex:** Kör målscenariot med en epic, tre tasks och två Workers från TeamPlayer-val till main-merge. Inkludera taskkorrigering och en epicändringsbegäran; lägg en liten efterföljande epic för att verifiera fortsatt loop. Samla en sammanhängande tidslinje.

**Resultat och kontrakt:** Endast en epic är aktiv åt gången och varje leverans går genom rätt roll. Autonomi omfattar scheduling/review/merge; extern input hanteras i Attention. Själva produktbackloggens tasks ersätts inte av testepicens ID:n.

**Acceptans**

- [x] **F-41.A1:** Tre tasks granskas, integreras och slutgranskad epic mergeas till main utan manuell scheduling/merge.
- [x] **F-41.A2:** Task- och epickorrigering återgår till rätt agenter och kräver nya aktuella godkännanden.
- [x] **F-41.A3:** Nästa epic startar från uppdaterad main; workergräns, rollgränser och Donevillkor kan bevisas.

**Verifiering:** Verkligt Herdr/Codex/Git/TeamPlayer-prov med oberoende kontroll av Git, tester, roller och tidslinje.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Aktuellt leveransunderlag 2026-10-20:** F41:s tre funktionskriterier är verifierade på fryst källkod `eae85f1779a602ddbfaa74a4a314d9f9bacee12d`. Den riktiga R18-kedjan genomförde A/B/C, en taskkorrigering i samma Worker, en API-korrigering till samma Integration och därefter hela nästa epic/task D utan operatörsscheduling eller merge. Prov-main gick `2631592 → 1ddaa78 → e685602`; nästa epic/task har exakt första leveransens mainbas. Båda provepics och fem tasks är faktiskt Done i färsk TeamPlayer-avstämning/User105. Alla Workers, Integrations och Coordinator är fysiskt STOPPED och alla slots null. Sex, åtta och tre fullständiga reviewdelar samt nya aktuella godkännanden verifierade. 673 tidslinjesampel visar högst två reserverade Workers och en oavslutad epic. Läsande slutaudit kontrollerade Git-föräldrar, tester, sessioner, aktuella kvitton och fysisk inaktivitet med noll DB-ändringar. [Slutprov](docs/coordinator/F-41-native.md), [faktiska kvitton](docs/coordinator/F-41-native-final.json), [beständigt privat arkiv](docs/coordinator/F-41-native-archive.json).

**Levererad implementation:** Valfri SHA-bunden Linuxprofil, separat broker för Worker-egencommit, isolerade testkommandon, journalförd automatisk Integration-aktivering, bounded strikt ACK-observation och säkra förberedelse-/dispatchgränser. Exakt egen task-spec är läsbar för guarded startup. En separat betrodd katalog verifierar tidigare Done-tasks med deras egen review-/leveranskontext; den får aldrig ersätta en saknad egen startspec. Tomma val bevarar äldre konfigurationshash/kataloger. [Kontrakt och recovery](docs/coordinator/F-41-execution.md), [före-kod-beslut](docs/coordinator/F-41-runtime-plan.md).

**Verifiering:** Senaste berörda grupper:56 taskvals-/beroendefall PASS219.55s, fyra kompletta tvåleveransvarianter PASS371.07s och35 scheduler-/kontroll-/kompositionsfall PASS414.40s. Tidigare samma oförändrade övriga moduler:68 start-/aktiveringsfall PASS42.15s,94 gräns-/MCP-/brokerfall PASS456.42s plus två separat körda riktiga kernelprov PASS3.89s. Överlappande historiska grupper summeras inte. Ruff/build/READMECLI och exakt wheel78 moduler/sex policies passerar. Nativeversion0.162.1 på Linux; inga globala Codexinställningar ändrade. Förlorad initial rootstart gav noll claims/tasks, stoppades fysiskt utan resend och bevarades före ny registrering; observer-restart efter transient SQLite-läsfel påverkar inte produktjournalerna. [Historik](docs/coordinator/F-41-history.md).

**Verifierad kodleverans 2026-10-20:** Bootstrap Integration granskade exakt task7bd9c19 mot E10bas68d8249/mainb6ceb995 och sparade full aktuell review. GitAdapter under common-dir flock gav no-ff21b60d748388aac89bee6e03b92bb2ad07df34cc, rätt parents/identiskt träd och inga adopterade produktresurser. På faktisk merge: sex eftertester PASS127.50s,25 samlade runtime-/migrationsfall PASS5.58s; ruff/build/READMECLI/wheel78 moduler+sex policies och91 oförändrade nativekällor PASS. F41 Done25/User105, beskrivning synkad26, efter färsk CAS/återläsning; kriterier3/3. [Slutreview/leverans](docs/reviews/F-41-final.md), [maskinunderlag](docs/reviews/F-41-final.json), [eftertest](docs/reviews/F-41-post.xml). E10 är därefter samlat verifierad och Done14 genom PR10/main55563d2; F42 är nästa kandidat.

## Epic E-11 Återhämta körningar efter avbrott och omstart

**Fas:** 11. **Prioritet:** P1. **Kanban-status:** Done. **TeamPlayer Epic-ID:** `c1a21c17-3fcf-4f15-800d-c69f61d07df8`.

**Körbar:** Ja — E-10 Done14/PR10/main55563d2 är verifierad; externa villkor anges per task. **Beroende:** E-10 Done på main.

**Källa:** A §§11–14, 28, 45; W §§17–18, 23–25, 35–40.

### Resultat och omfattning

Operatören kan starta om orchestratorn och återuppta verifierbart arbete utan dubbla sessioner, förlorade beslut eller felaktiga Done-statusar.

**Ingår:** Startavstämning, återanslutning, in-flight-operationer, väntande synk och kontrollerade avbrottsprov. **Utanför:** Automatiskt skapande av ersättningsworktree eller gissad återskapning av förlorad kod/session.

**Gemensamma regler:** tillämpa samtliga sex kontrakt ovan och de ingående taskernas förvillkor. **Risk och beslutspunkt:** SQLite, Git, Herdr och Kanban kan beskriva olika lägen. F-42 ger en explicit avstämningsrapport innan F-43/F-44 återupptar sidoeffekter.

### Tasks och beroenden

| Task | Leverans | Taskberoenden utöver epicens beroende | Prioritet |
| --- | --- | --- | --- |
| F-42 | Stäm av SQLite Git Herdr och TeamPlayer vid start | E-10 | P0 |
| F-43 | Återuppta verifierade sessioner och parkerade tasks | F-42 | P0 |
| F-44 | Återställ halvfärdiga starter merges och synkskrivningar | F-43 | P0 |
| F-45 | Verifiera återhämtning genom avsiktliga avbrott | F-44 | P1 |

### Epicacceptans

- [x] **E-11.A1:** Omstart återfinner fungerande runs och återupptar rätt session/övervakning.
- [x] **E-11.A2:** Halvfärdig start, merge och synk slutförs eller eskaleras utan dubbel operation.
- [x] **E-11.A3:** Saknade/avvikande resurser ger konkret Attention och avbrottsprov bevarar arbete.

**Slutleverans 2026-12-09.** PR #11 gav main-merge `d955180`. Samtliga tre kriterier är verifierade. [Granskning och eftertester](docs/reviews/E-11-final.md).

Epicen följer dessutom den gemensamma definitionen av Done. Acceptansen verifieras genom taskernas underlag och ett samlat prov av epicens resultat.

### Task F-42 Stäm av SQLite Git Herdr och TeamPlayer vid start

**Epic/fas/prioritet:** E-11 / 11 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `995ac9d9-31d6-4e87-ba5b-d8524fb2b298`.

**Körbar:** Klar — granskad Task → E11 no-ff cf37091 och32 eftertester PASS; TeamPlayerDone9/User105 återläst.

**Källa:** A §§11–14, 28, 45; W §§35–40. **Berör:** Recoveryservice, runtimeinventering, statusrapport.

**Beroenden:** E-10. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera en läsande reconciliation av alla oavslutade runs, reservationer och väntande operationer innan ny scheduling aktiveras. Jämför beständiga referenser med Git, Herdr/sessionstatus och TeamPlayer; klassificera verifierad, återupptagbar eller avvikande körning.

**Resultat och kontrakt:** Avstämningen får inte härleda färdig kod från Kanban eller skapa ny session för att dölja avvikelse. Extern tjänst som är otillgänglig ger osäker status och pausad berörd automation. Rapporten anger observerade ID:n/commits, orsak och nästa tillåtna åtgärd.

**Acceptans**

- [x] **F-42.A1:** En komplett matchande run identifieras med samma worktree, branch, session och state.
- [x] **F-42.A2:** Saknat worktree, annan HEAD eller Kanban Done utan mergeunderlag ger konkret avvikelse.
- [x] **F-42.A3:** Herdr/TeamPlayer-nätfel stoppar ny osäker scheduling men ändrar inte Git eller bevisar förlust av session.

**Arbetsläge:** Levererad från task/e11-f42 source94f023d (funktionell e81048d) till E11 cf37091. Inga produktresurser adopterade; bootstrap Integration använde GitAdapter med separat faktisk review och common-dir flock. E11 Active10/egenacceptans0/3.

**Verifiering:** Funktionell source `e81048d027dc941a94b3dc6f077f6531dfdb7c81`. 30 slutprov PASS93.72s,72 riktade register-/Coordinator-/leveransprov PASS220.96s och69 kärnprov PASS71.68s;142 unika fall efter avdrag för överlapp. Temporär faktisk Git/SQLite och MCP SDK, kontrollerade runtime-/boardpeers; inga nya nativeanspråk. Read-only/query_only, återöppnad DB, resurs-/HEAD-/Done-drift, otillgängliga adaptrar, SQL/Git/boardrace, valets boardbindning, egen brokerkedja/äldre tip, scoped rapport, parkerat arbete, passiv input och riktig tvåepics-/korrigerings-/lost-reply-pipeline ingår. Blockerande fynd99 PASS/1 FAIL på db1a5f8 rättades med processlokalt originalobservatörsregister; ingen startfabrik i läsning, och exakt leveransfall återtestat PASS. Ruff/build/READMECLI/wheel79 moduler+sex policies samt216 dokumentlänkar PASS. [Kontrakt och underlag](docs/recovery/F-42-startup.md), [maskinunderlag](docs/recovery/F-42-verification.json). Bootstrap Integration APPROVED aktuell source94f023d mot E11/mainc43c9e6, full diff152067bytes/SHA25641e509ca9683af0f20ade58bc839eacb9b861721ada6e2b99fa5e571628c6c1c. Faktisk no-ff `cf3709132e33773aa9b0fa4664bfdd588c7ca260`/op `bda3f64d-dc1e-4d1e-a9ea-5fa5799e5076`, rätt parents/identiskt träd. På faktisk merge:32 eftertester PASS199.92s/exit0, Ruff/build/READMECLI/wheel79 moduler+sex policies/86 pins PASS. TeamPlayerDone9/User105 synkad och återläst. [Slutreview/leverans](docs/reviews/F-42.md), [maskinunderlag](docs/reviews/F-42.json), [eftertest](docs/reviews/F-42-post.xml). Vid F42-leveransen E11 Active10/egenacceptans0/3; nu Active11 och F43 NeedsApproval5.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

### Task F-43 Återuppta verifierade sessioner och parkerade tasks

**Epic/fas/prioritet:** E-11 / 11 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `bb3488c7-5c64-48ac-b105-72036fda275e`.

**Körbar:** Klar — APPROVED source6cf4782; faktisk Task→E11no-ff9dba975 och21 eftertester PASS280.36s/exit0; TeamPlayer Done11/User105 återläst.

**Källa:** A §§7, 23, 28, 45; W §§17–18, 38. **Berör:** Recovery, Herdr/resume, reservationsåterställning.

**Beroenden:** F-42. **Externa förutsättningar:** X-01 och X-02 för verkliga återanslutningsprov.

**Arbetsinstruktion för Codex:** Återanslut verifierade Coordinator-, Integration- och Worker-sessioner och återställ övervakning. Bevara parkerade tasks och sparade svar; använd samma slotkontroll vid resume. Hantera saknad anslutning separat från förlorad sessionsdata.

**Resultat och kontrakt:** Kan runtime återuppta beständig Codex-session används samma sessionidentitet. Annars krävs Attention med explicit åtgärd. Ingen ny Worker tilldelas förrän ägarskap/inaktivitet är fastställt. Parkerat arbete återupptas bara med nödvändig input och ledig slot.

**Förtydligat kontrakt:** [F43 återanslutning och övervakning](docs/recovery/F-43-sessions.md). Betrodd operatörskomposition återkopplar originalregistreringar utan startfabrik. Varje övervakningspoll gör färsk avstämning; sparat övervakningsläge är ingen behörighet. Tekniskt återhämtningshinder ger beständig Attention med konkret operatörsåtgärd, bevarad affärsfas och slot samt separat verifierad TeamPlayer-synk. Parkerade tasks utan svar stannar parkerade. Ett sparat F32-beslut återupptas med originalnyckel och befintlig slotkontroll; okänt promptsvar observeras utan omsändning. Generell återställning av halvfärdiga starter/merge/synk hör till F44.

**Acceptans**

- [x] **F-43.A1:** Omstart under arbete återansluter samma sessioner utan fler agents/runs.
- [x] **F-43.A2:** PARKED och väntande svar finns kvar efter omstart och följer workergränsen vid resume.
- [x] **F-43.A3:** Ej återupptagbar session ger Attention och inget automatiskt ersättningsworktree.

**Verifiering:** Slutliga21 PASS101.30s efter verkligt nativefynd/rättning: färskt ägarvaliderat subjekt vid okänd resume efter slotreservation. Riktigt Herdr0.9.3/Codex0.162.1/TeamPlayer: controllerförlust med samma sessioner/processer, PARKED/sparat svar/full kapacitet/samma-session-resume med ett input, samt saknad referens→Attention utan ersättning. A1:s positiva AST-väg är oförändrad efter rättningen; A2/A3 kördes på rättad snapshot. Ett extra A1-försök är uttryckligen ogiltigt och räknas inte. Alla agenter STOPPED/inga slots; två tekniska journaler på stängda provresurser bevaras för F44. Historiska119+7 grupper kvalificeras; inga överlapp summeras. [Nativebevis](docs/recovery/F-43-native.json), [slutliga21](docs/recovery/F-43-r2-unit.xml), [review](docs/reviews/F-43-progress.md).

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Slutleverans 2026-10-29:** Review av exakt task `6cf4782062b3cb55ee1820ed801e7f0f29049181` mot epic `a07dfc64a7e44b5ad36ab8e0d4cbaddb7bb6b15a`/main `c43c9e679077cd5e7f5a70454c38ea0d0af0a83b`. Faktisk no-ff `9dba9758bab4e9e927480abfbddca6c0970621da`, operation `adb61676-e354-472c-9164-5f263b4df619`, rätt parents och identiskt granskat träd. På merge:21 eftertester PASS280.36s, Ruff/build/CLI/wheel81+sex policies/91 pins PASS. [Slutreview](docs/reviews/F-43.md), [maskinunderlag](docs/reviews/F-43.json), [eftertest](docs/reviews/F-43-post.xml). Task Done11 och E11-description Active12 återlästa; egenacceptans1/3. F44/F45 och E11-mainleverans återstår.

### Task F-44 Återställ halvfärdiga starter merges och synkskrivningar

**Epic/fas/prioritet:** E-11 / 11 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `6c45d324-00ea-473e-822b-9d31947efc75`.

**Körbar:** Klar — sourcea4c09df APPROVED, faktisk Task→E11no-ff18415ef,12 eftertester PASS150.22s/exit0; TeamPlayer Done8/User105 återläst.

**Källa:** A §§28–30, 45; W §§23–26, 33, 40. **Berör:** Operationsjournal, Git, TeamPlayer, slotstate.

**Beroenden:** F-43. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Implementera återställning för avbrott före/efter varje start-, merge-, test- och synksteg. Återfinn skapade resurser och merge-SHA, avgör vilket verifieringssteg som saknas och fortsätt endast den säkert återförsökbara delen. Kontrollera reservationer mot faktisk runtime.

**Resultat och kontrakt:** Git-merge som redan är utförd upprepas inte. Testunderlag utan säkrad commitkoppling körs om. Okänt externt utfört steg avstäms eller eskaleras. Manuella Git/Kanbanändringar skrivs inte över utan verifiering; cleanup påverkar inte osäkrat arbete.

**Förtydligat kontrakt:** [F44 originaloperationer](docs/recovery/F-44-operations.md). Betrodd operatör väljer en beständig originalidentitet; ursprungliga tjänster behåller behörighet, lås och aktuell Git-/board-/runtimevalidering. Ohanterade/okända utfall eskaleras utan adoption eller ersättningsresurs.

**Acceptans**

- [x] **F-44.A1:** Avbrott efter skapad session men före lokal slutregistrering återfinner ägd session eller eskalerar utan dubbel start.
- [x] **F-44.A2:** Avbrott efter task/main-merge återfinner merge-SHA och återupptar verifiering/statussynk utan ny merge.
- [x] **F-44.A3:** Okänt kommentarutfall och avvikande worktree ger avstämning/Attention i stället för dubbla sidoeffekter.

**Verifiering:** Felinjicering vid dokumenterade operationsgränser i temporärt Git/SQLite och adaptrar med okända svar.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Aktuellt 2026-10-29:** Kod3c23271; slutliga recovery-/leveransprov pågår före review/merge/Done. Båda F43-monitorjournaler på stoppade provresurser är faktiskt avstämda utan native-/boardskrivningar, återstart eller ändrade affärsruns/slots. [Faktiskt kvitto](docs/recovery/F-44-native-settlement.json). Ingen maskinomstartsacceptans intygas.

**Slutverifierad kandidat:** Funktionell kod `c2be7d9436f34b6918cceeafbfd6c661c092928d`;30 slutliga recoveryprov PASS352.36s och24 leverans-/tvåepicsprov PASS1343.36s,54 unika fall utan dubblerad historik. Ruff/build/READMECLI/wheel82 moduler+sex policies/90 pins/credentialsökning/länkar PASS. Riktigt stoppat nativeprov avstämt med redovisad tidigare källversion, inga nya native-/boardskrivningar. Bootstrap Integration granskar exakt slutlig task-/epic-SHA före no-ff och eftertest/Done. [Underlag](docs/recovery/F-44-verification.json).

**Slutleverans 2026-10-29:** Exakt task `a4c09df16f3d718e83745f7bd648fb83cc99d4b9` mot epic `3c5eb90630ddf6b7ca0af7a50b6e42014c5bade4`/main `c43c9e679077cd5e7f5a70454c38ea0d0af0a83b`. Funktionell kod `c2be7d9436f34b6918cceeafbfd6c661c092928d`. Sparad faktisk review/full diff111299bytes; GitAdapter/common-dir flock gav no-ff `18415ef3a84fabcb4df27172c84197bfa51bebb4`, operation `690bd57a-69dc-4a3a-a856-0eb0f4fc589a`, rätt parents och identiskt granskat träd. På merge:12 eftertester PASS150.22s/exit0 samt Ruff/build/CLI/wheel82moduler+sex policies/90pins/diffkontroll PASS. Före merge30+24 aktuella fall/54 unika PASS; äldre överlapp och avbruten fixturkörning räknas inte. [Slutreview](docs/reviews/F-44.md), [maskinunderlag](docs/reviews/F-44.json), [eftertest](docs/reviews/F-44-post.xml). Task Done8/User105 återläst; E11 kvar Active/egenacceptans2/3 inför F45 och samlad mainleverans.

### Task F-45 Verifiera återhämtning genom avsiktliga avbrott

**Epic/fas/prioritet:** E-11 / 11 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `da58688a-6542-49f4-be40-8df908a08ee0`.

**Aktuell verifiering:** R5 levererade samtliga fyra provtasks och provepicen till lokal HerdrTests-main. Avbrottsmatrisen är verifierad. F-45 integrerades i E-11 med `1cfc5f6`. [Granskning och eftertester](docs/reviews/F-45.md). [R5-protokoll](docs/recovery/F-45-r5.md). Korrigeringsmerge `5d7f917` passerade 80 samlade tester.

R5 har fyra egna tilldelade provtasks. Den första läsningen av projektets tasklista överskred transportens standardgräns på 1 MiB. Använd adapterns befintliga begränsning på 16 MiB även för det inkommande SSE-meddelandet och verifiera mot tavlan före start.

**Godkänd utökning 2026-12-08.** Vid samlad slutkontroll ska en redan levererad Workers aktuella inaktivitet kunna verifieras efter terminalbyte. Bind leverans, stopp, generation, registrerad session och aktuella process- och terminalobservationer till samma task. Bevara frysta provkällor och journaler. Otillräckliga bevis ska ge en konkret blockerare. Kontrollens resultat ger ingen rätt att starta om en Worker, frigöra en slot eller byta dess terminalbindning.

**Källa:** A §§28, 45; W §§17–18, 35–40. **Berör:** Avbrottsmatris, verkliga integrationer, runbook.

**Beroenden:** F-44. **Externa förutsättningar:** X-03: isolerad drift/testmaskin där process- och maskinomstart får provas; X-01 och X-02.

**Arbetsinstruktion för Codex:** Kör avbrottsprov för dödad orchestrator, tappad SSH, omstartad Herdr, terminerad Codex och omstartad målmaskin. Dokumentera återställning av arbete, parkering, reviews, merges och synk. Pi-omstart körs om Pi är vald driftmiljö; annars anges faktisk målmaskin.

**Resultat och kontrakt:** Avbrott görs i ofarlig testmiljö. Varje scenario definierar startläge, avbrottspunkt, förväntad fortsättning eller Attention och bevis efter återstart. En simulerad processdöd räknas inte som verifierad maskinomstart.

**Acceptans**

- [x] **F-45.A1:** Verklig tjänst/Herdr/session-omstart återupptar verifierbart arbete utan dubbla Workers eller merges.
- [x] **F-45.A2:** Borttagen resurs ger begriplig Attention och sparat arbete/logghistorik bevaras.
- [x] **F-45.A3:** Samtliga avbrottstyper har resultat och återställningssteg; målmaskinomstart verifieras i vald miljö.

**Verifiering:** Verklig avbrottsmatris plus kontroll av runs, sessions-ID, commits och synkavsikter efter omstart.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

**Historisk förutsättning 2026-10-29 (besvarad 2026-12-03):** [Avbrottsmatris och provplan](docs/recovery/F-45-test-plan.md) förberedd. Fråga om målmiljön är ställd och ännu obesvarad. X-03/F45.A3 kräver faktisk maskinomstart; container-/processomstart ersätter inte detta. Nästa ansvariga roll är operatör/användare, därefter bootstrap Worker. Inga senare beroenden kringgås och E11 förblir Active.

**Aktuellt val 2026-12-03:** Användaren väljer denna Pi. [Provplan och testprojekt](docs/recovery/F-45-test-plan.md) anger isolerat återanvändbart Git-repo, egna beständiga provdata och märkt provepic i befintliga TeamPlayer-projektet. Operatören behöver spara annat arbete och återansluta efter den sista, förberedda omstarten. Kraven/acceptansen är oförändrade0/3; dokumentuppdateringen innebär ingen passerad provgrind eller startad implementation.


**Förberedelse startad 2026-12-03:** InProgress6/User105, task/e11-f45 från E11bas8cdbcf4. Användaren begär att testrepo/projekt förbereds. Första etappen skapar isolerad Git-fixture/SQLite/loggar och märkt provepic med User105-tasks; inga nativeagenter, avbrott eller omstart startas. Acceptans0/3 tills verkliga F45-prov genomförts.

**Verifierad projektförberedelse 2026-12-03:** Användarens [HerdrTests](https://github.com/johanLstang/HerdrTests) var tomt; seedfe8a3a1 är publicerad och återläst. Fyra provtasks (A/B/C/D) i PROV F45-r1 med User105 och C→A/B-dependenser verifierade. Baseline1 PASS; oracle6 mot separat temporär referens och två negativa mutationer verifierade. Noll registrerade runs/slots, inga taskimplementationer eller native-/avbrottsprov. [Förberedelsekvitto](docs/recovery/F-45-preparation.json). F45 förblir Active och inte Done.

**Native runner och faktisk trustgrind 2026-12-03:** [Runner/runbook](docs/recovery/F-45-runner.md), [native delresultat](docs/recovery/F-45-native-progress.json), kodcommit `4a1e148`. Dedikerad hc-f45-r1/server0.9.5 och Codex0.172.0; fryst implementation, OS-profiler/testisolering PASS, recorder5 och composition/recorder8 PASS. Första read-only kontrollpunkten har0 findings. Separat preflight startad genom produktservices: originaltaskrun252a82df/slot1, startoperatione8c64054, agent hc-e8c64054a80740ffaf64e371/w1:p1. Faktisk Codex-dialog **Trust this folder** gäller den egna preflight/repo. Agent get/visible read verifierade; inget uppdrag levererat, ingen nativegrind/merge/avbrott. Installerad herdr --skill kräver användarbeslut innan dialog besvaras; konkret fråga ställd om endast F45-preflight och HerdrTests. F45 **NeedsApproval9/User105 → Attention**, E11 Active16, provboard Pending. Nästa roll användaren för trustbeslut, sedan operatören som återanvänder ursprungligt startintent; skapa ingen ny run/agent/slot. F45-acceptans0/3 och Pi-omstart återstår. Baselinebackup är inte aktiv återstartskontrollpunkt.

**Trustbeslut 2026-12-03:** Användaren: “They are both approved”, avser F45-preflight/repo och HerdrTests. Beslut sparat privat, faktisk foldertrust vald i originalagenten. F45 återläst InProgress10/User105, lokal Active. Återanvänd samma run/start/slot. Beslutet gäller repositorytrust; ingen allmän approval för nya externa hooks eller verktygsdialoger fabriceras.

**Separat hookgrind 2026-12-03:** Båda repositorytrustbesluten är genomförda/fortsatt giltiga. Codex0.172.0 kräver separat review av ändrad SessionStart-hook `bash '/home/stang/.codex/herdr-agent-state.sh' session` i ~/.codex/hooks.json. Scriptets faktiska lokala sessionsrapportering läst, hash sparad och konkret användarfråga ställd; ingen generell trust eller fabricerad SessionStart-event. Native Worker har implementerat answer/test, oberoende bwrap-unittest1 PASS och avslutat BLOCKED utan commit eftersom Herdr saknar verifierad sessionsbindning. Read-only CodexAdapter matchar exakt original-ACK och tid före deadline; den observationen ersätter inte runtimeauktoritet. Kontrollen `preflight-registration-blocked` säkrar original-DB/Git/även ocommittade filer. Samma run252a82df/slot1/start e8c64054 behålls, ingen assignment-omsändning. F45 **NeedsApproval12/User105 → Attention**, E11 Active17, provepic/tasks fortsatt Pending; acceptans0/3. Nästa roll användaren för exakt hooktrust, sedan operatören som verifierar faktisk originalbindning och upprepar endast observationssteg. [Native delresultat](docs/recovery/F-45-native-progress.json).

**Godkänd hook och korrigerat native-startprov 2026-12-03:** Användaren godkände exakt Herdr SessionStart-hook. Codex visar Trusted. Native /resume av samma tråd var no-op; efter dokumenterad /compact och separat fortsättningskontroll rapporterade den verkliga hooken samma original-SID. Original TaskStartService verifierade process/cwd/session och bevarad tidsenlig ACK, task WORKING, utan omsänd assignment eller ny Worker. Broker workspace godkänd och isolerat unittest1 PASS. Första worker_commit nekades före broker av faktisk Codex-policy: `MCP tool call requires approval, but approval policy is never`. Detta är fel i provets launchkonfiguration (inga godkända skrivverktyg), inte en misslyckad Git-commit. Ursprungligt ocommittat arbete/journal/config bevaras; ingen framgång eller ändrad runtimefingerprint fabriceras. En separat korrigerad provrevision förbereds med exakt rollkatalog och explicit verktygsbeslut före start, samma två godkända repositories och oförändrad provboard. Första preflighten stoppas genom sin originalservice med faktisk fysisk stoppverifiering; den räknas inte som godkänd nativegrind eller avbrottsmatris. F45 InProgress13 under korrigeringen, acceptans0/3.

**Verktygsauktorisering inom befintligt provuppdrag:** R2 fryst/förberedd men aldrig native-startad; bevaras oförändrad. Korrigerad R3 registrerar det redan givna användaruppdraget att köra F45-provet (”Ok, go agead”) som källa för endast nödvändiga24 rollverktyg i dessa två provrepos och befintlig PROV-board. Inget separat användarbeslut om en uppräknad verktygskatalog påstås. Underlaget anger verklig instruktion och tolkningens snäva scope, source USER_AUTHORIZED_F45_TEST_RUN, exakt scope-hash och tid. Repository-/hooktrust har separata verkliga beslut. Produktens nativegrind, roll-/runtime-/Gitkontroller och max två Workers kvarstår; inga globala toolgrants.

**Aktuell native-baslinje 2026-12-03:** R3 från8f44153 har faktisk brokercommit22d866b/test1/clean worktree/fysiskt STOPPED, aktuell Coordinator-ACK och ommätta OS-gränser: nativegrind PASS. Coordinator cb737074/session01a23c47 och Integration epicrun1a963a9f/session01a23c4a registrerade genom originalservices; stabil claimnyckel f45-r1-r3-first-claim. Integration kör de verkliga PROV-tasks som User105; A brokercommit41af5b1/test5/READY inför review och B startad i andra sloten, C beroende A/B, D explicit inputgrind. Final epicreview/mainleverans hålls till faktisk recoveryverifiering. Kontrollpunkter före claim och under aktiva Workers har read-only audit0 findings. SSH localhost-hostkey verifierad lokalt men befintlig BatchMode-auth ger Permission denied; ingen credentialkonfiguration ändrad och SSH-avbrottet ej utfört. F45 InProgress15/Active, E11 Active18/egenacceptans2/3, acceptans0/3. [Delresultat](docs/recovery/F-45-native-progress.json).

**Upptäckt och korrigering av recoveryrollkontext:** Den faktiska R3-auditen baseline-workers-active är DRIFT/scheduling_allowed=false: Root/Integration LIVE, men A/B har RUNTIME_BINDING_UNVERIFIED. Tidigare notering om audit0 avsåg bara top-level findings och var ofullständig; ursprunglig rapport bevaras. SessionRecoveryService observerar Workers via Integration-livscykelns read-only/MCP-profil trots separat registrerad Worker-profil. Korrigering inom F45: använd den betrodda ursprungliga TaskResumeService-livscykeln för Worker-observation, validera samma store/settings/server/codex och låt ordinarie runtimekontroller fortsatt binda exakt Worker-start/MCP/session/process. Integration behåller sin egen livscykel. Även globala och per-run/per-operation-findings räknas vid rapportering. Gatewayns frysta R3-källor/argv/registreringar ändras inte; den uppdaterade operator-recoverykompositionen får separat verklig källpin/review/verifiering. F45-acceptans fortsatt0/3 tills nativefix och avbrott verifierats.

**Ytterligare native adapterfynd:** Integrationens långa riktiga Codex-tråd passerade1MiB och nekas av CodexAdapter som CODEX_METADATA_TOO_LARGE. Native transportmaskerar detta som TEAMPLAYER_CONNECTION_FAILED trots att separat boardläsning lyckas. R3 fryst källa/journaler behålls och hotpatchas inte. F45 korrigerar bounded metadatagräns till8MiB (samma storleksordning som befintlig journalgräns), bibehåller exakta session/cwd-kontroller och verifierar avvisning över taket. TeamPlayer-anslutningswrapper ska behålla faktiska consumerfel och fortsatt sanera verkliga transportfel/hemligheter. Dessa verkliga fynd och aktuellt Review/PARKED-läge sparas; ny native-verifiering krävs för uppdaterad källa, inga gamla resultat tillskrivs nya adaptrar.

**Senast verifierade läge:** [Nativefynd och kvarvarande steg](docs/recovery/F-45-native-findings.md):33+21=54 riktade tester samt Ruff/build/diff PASS för faktiska recovery-/adapterrättningar. Uppdaterad operator-audit ser C LIVE med korrekt Workerprofil och D STOPPED; original Integration saknas efter ett operatörsmisstag (ctrl+c på idle session). Faktisk recoveryjournal innehåller ATTENTION/RUNTIME_MISSING_UNCONFIRMED, inga nya sessioner/start/prompt/merges eller obevisad slotrelease. R3 är oförändrad och bevarad; A/B Done, C review och D PARKED. Tidigare audit0-notering om aktiva Workers var ofullständig och räknade bara globala fynd; originalrapport är DRIFT och bevarad. F45 NeedsInput19/User105 → Attention; E11 Active19/egenacceptans2/3. Nästa input är användarens SSH-anslutningsväg/alias; utvecklaren fortsätter sedan verifierad recovery/nativeomprov och avbrottsmatris. Pi-omstart återstår efter ny aktiv kontrollpunkt. Acceptans0/3; ingen senare beroende feature plockas.

**SSH-väg bekräftad av användaren:** “Yes, I am doung this now. It worls” efter frågan om SSH från annan dator. F45 återupptagen InProgress20/User105; lokal Active. Förbered ett avgränsat verkligt SSH-disconnect/reconnect-prov med kernelverifierad SSH-processkedja, beständiga före-/efterdata och separat jämförelse av app-/Git-/run-/slot-/sessiondata. Befintlig R3-Attention är uttryckligt startläge och får inte räknas som reparerad pipeline. Ingen systemomstart eller Herdr-/Codexstopp utförs i SSH-provet. Transportmarkörer är observationsdata, ingen recoveryauktoritet eller godkänd F45-acceptans.

**SSH-armning förberedd:**17 pytestfall PASS (10 negativa SSH-/identitets-/evidensfall och7 checkpointfall), Ruff PASS. Privata SHA-bundna recorder-/planfiler och `F45/r1/ssh-test` är färdiga. Lokalt icke-SSH-anrop avvisat utan armningsdata. Läsande `ssh-01-pre-arm`: SQLite integrity ok, Git/bundle/Herdr exit0 och sex arbetsfilsarkiv utan osäkerhet. Nästa användarsteg är verklig armning i eget SSH-fönster och svaret `armed`; anslutningen hålls öppen till operatörens kontrollpunkt och instruktion. Ingen faktisk disconnect/reconnect, reboot eller godkänd F45-acceptans ännu. TeamPlayer InProgress22/E11 Active20 återläses; detaljer i [provplanen](docs/recovery/F-45-test-plan.md).

**SSH01 recorderfel och rättning:** Verklig ARMED/post och färsk förecheckpoint verifierades innan användarens frånkoppling. Efteråt saknas båda originalprocesserna men signal.json är0 bytes; ingen framgång registreras och originalevidens bevaras oförändrad. Läsande eftercheckpoint verifierar samma databastabeller/Git-refs/worktrees/arbetsfilsarkivhashar och nativeidentiteter/completionräknare. Upprepad signal under originalskrivning reproducerar tom markör i isolerad barnprocess. Rättad signalblockering och atomisk exklusiv publicering,20 tester PASS/Ruff PASS. Privat source02/plan02/nytt evidensmål, gammal wrapper sparad; samma ssh-test-kommando utan --after används för ny armning. Källa och detaljer i [provplanen](docs/recovery/F-45-test-plan.md). InProgress23/E11 Active21;0/3 acceptans, ingen reboot eller taskintegration.

**SSH02 verifierat:** Verklig ARMED, färsk förecheckpoint, observerad SIGHUP, originalprocesserna borta och ny SSH-process/RECONNECTED på samma boot. Eftercheckpoint visar integrity ok, samtliga SQLite-tabeller oförändrade, samma refs/graf/worktrees och sex arbetsfilsarkivhashar samt nativeidentiteter/completionräknare. TeamPlayers status/version/ägare oförändrade under fallet. Avgränsat SSH-fall PASS med deklarerad befintlig Integration-Attention; ingen reparerad pipeline påstås. [Resultatkvitto](docs/recovery/F-45-ssh-result.json) och [provplan](docs/recovery/F-45-test-plan.md). F45-acceptans0/3, InProgress24/User105; E11 Active22/egenacceptans2/3. Retentionfrågan för D ställd till användaren; inget beslut sparat utan faktiskt svar. Uppdaterat nativeomprov/övriga avbrott/slutlig Pi-omstart återstår.

**Retention7 beslutad:** Användaren svarade “ok, kör på det” efter förklaringen om7 som ofarligt provvärde. Privat beslut/input-ID9858cc23-4dc4-4d93-a0c9-48f5e3a39463 binder ursprunglig D-run/session/blocker. Ordinarie kontrollanrop resume_task nekades FORBIDDEN; separat läsande kontroll ger INTEGRATION_RUNTIME_MISSING.0 DB-skrivningar/0 produktregistrerade inputoperationer; D är faktiskt STOPPED/PARKED, samma session/slotNone. Prov-D administrativt Blocked8, inget nytt användarvärde saknas. Ingen direktväg förbi runtimegrinden används. [Beslut/utfall](docs/recovery/F-45-retention-input.json). Nästa tekniska åtgärd: separat nativeomprov med uppdaterad källa och egna identiteter, tidigare failure bevarat; säkra gamla Workers genom originalservice före nya starter. F45 InProgress25 och E11 Active23/egenacceptans2/3;0/3, ingen ny nativekedja eller omstart ännu.

**Nytt nativefynd före säkring av gammal C:** Installerad Codex0.173.0/SHA873b852 skiljer från R3-pin0.172.0/SHA28c24ad. Original C-/Coordinator-processernas faktiska /proc/exe har fortfarande ursprunglig28c24ad, bevarat kernelunderlag. Stoppförsöket nekades före intent med EXECUTION_POLICY_FILES_UNVERIFIED; inga gamla slots/fria resurser fabriceras. Nödvändig rättning inom F45: separat intern stoppverifiering mot originalets faktiska processimage/hash och samtliga registrerade identiteter, medan vanlig observation/start/resume fortfarande kräver installerade policyfiler. [Kontrakt före rättning](docs/recovery/F-45-runtime-pin-drift.md). Inga ändrade pins, globala binärer eller R3-gatewayfiler; faktisk ny verifiering krävs.

**Separat R2 förberett och nativegrind verifierad:** Source3ddb298 rättar stoppobservation vid utbytt installerad Codex via originalets verkliga /proc-executable/SHA, utan ändrade normala start-/resumegrindar.97 unika riktade tester PASS,2 explicit opt-in nativeprov SKIP; Ruff/build PASS. Faktiskt original C STOPPED/PARKED/samma commit/session/slotNone; Coordinator STOPPED med samma stopoperation genom observerade pendingstadier. Installerad0.173.0 är endast R2:s nya pin; gamla0.172.0-pins/gateway bevaras och original-ELF arkiverad privat. R2 PROV-epic76f4c1fb-0af8-4d06-ac78-3e389e10d4f8 och fyra nya Pending/User105-tasks är registrerade i [underlaget](docs/recovery/F-45-r2.json). Ny faktisk preflight1d4b6add/session01a23d86: brokercommitbf0d540/unittest1 PASS/clean/fysiskSTOPPED, native MCP/Git/OS/ACK/stoppgrind PASS. Ny Coordinator04682a60/session01a23d88 ACTIVE och föreclaim-checkpoint VERIFIED/0 findings. Samma två godkända repon/mainfe8a3a1, egen state/server hc-f45-r2, inget original adopterat. [R2-plan/resultat](docs/recovery/F-45-r2.md). Native Coordinator får stabil claimnyckel f45-r2-first-claim; slutreview/test-main hålls till riktiga avbrottsresultat. F45 InProgress27/E11 Active24/egenacceptans2/3, acceptans0/3 och Pi-omstart återstår.

**F45 Controller-SIGTERM PASS och Coordinator-livscykel inför nästa avbrott:** Faktisk kontrollprocess2720030 avslutades SIGTERM/exit143; ny2784239 återfann samma runs/sessioner/slotar/arbetsläge, inga extra starter/resumes/input/commits/merges och oförändrade refs/arbetsfilsarkiv. D kvar WAITING_INPUT, Root/Integration CONNECTED. [Faktiskt kvitto](docs/recovery/F-45-controller-result.json). Inför planerad Herdr-/Pi-omstart behövs icke terminal Coordinator-park/resume: befintligt stop är terminalt och ska bestå. [Kontrakt före kod](docs/recovery/F-45-coordinator-park.md) kräver original ACTIVE-run, faktiska process/stopp/sessionbevis, maskin-/konfigurationsbindning, durable exakt resume-nyckel och atomisk uppdatering till verklig ny generation. Ingen gammal Done/STOPPED-run återöppnas, inget nytt agentverktyg och ingen R2-gateway hotpatchas. Acceptans0/3 tills hela matrisen är verifierad.

**Aktuellt verifierat R2-läge efter verklig Herdr-omstart:** A/B/C Done efter native review/faktisk merge/test/stopp; D PARKED/STOPPED utan slot och userbeslut7 bevarat utan leverans. [Integration-Codex exit/samma-session-resume](docs/recovery/F-45-codex-result.json) PASS med faktiskt native MCP OK. [Coordinatorns icke terminala park/resume](docs/recovery/F-45-coordinator-result.json) PASS: samma ACTIVE-run/session, ny verklig registrerad process, native coordinator_overview OK; separat operator sourceec9d246 och fryst native3ddb298.51 aktuella lifecycle/persistensfall+6 operatorscopefall PASS. Endast provserver hc-f45-r2 stoppades exit0/startades om. [Herdr-utfall](docs/recovery/F-45-herdr-result.json): terminal-ID byts trots samma workspace/tab/pane/cwd, så originalresume nekas COORDINATOR_PARK_PANE_CHANGED utan launch. Normal recovery registrerar Root/Integration/D Attention. Sex aktuella arkiv, samtliga run/session/slot/review/transition/externalref-data och refs/graf/worktrees oförändrade; bara recovery/synkjournaler ändrades. Fem äldre R1-worktrees ligger uttryckligen utanför R2-recorderns arkivscope och har eget tidigare underlag. Inga nya Workers/resumes/input/merges eller omskrivna bindningar. Detta är säker vägran, inte verifierad Herdr-återhämtning/A1. F45 NeedsInput30/User105→Attention för användarens sista manuella Pi-omstart efter säkrad föredata; [konkret plan/efterinsamling](docs/recovery/F-45-host-reboot.md). E11 förblir Active25/2of3. Efter boot krävs faktisk datakontroll och stödd verifierad terminalåterställning före input7/originalpipeline/slutreview. Acceptans0/3; ingen senare task väljs.


## Epic E-12 Härda orchestrering och gör drift spårbar

**Fas:** 12. **Prioritet:** P0. **Kanban-status:** Done. **TeamPlayer Epic-ID:** `be200a7c-4dad-47a1-a785-e25e84903124`.

**Levererad:** [PR #12](https://github.com/johanLstang/HerdrCoordinator/pull/12), main-merge `da7e0538ec11d704191f97991a615203b1bcdc0a`. [Samlad acceptans och slutverifiering](docs/reviews/E-12-final.md). **Beroende:** E-11 Done på main.

**Källa:** A §§8, 29–33, 46, 49–50; W §§3–4, 23–26, 33, 39–40.

### Resultat och omfattning

Operatören kan köra och felsöka orchestratorn med verifierade locks, tidsgränser, retries, mergevillkor, audit och återställningsinstruktioner.

**Ingår:** Fördjupad samtidighetskontroll, deadlines, idempotens, Git/policykontroller, runtime/auditlogg och driftacceptans. **Utanför:** Nya produktfunktioner utanför MVP, fler repositories/epics eller dynamisk scaling.

**Gemensamma regler:** tillämpa samtliga sex kontrakt ovan och de ingående taskernas förvillkor. **Risk och beslutspunkt:** Stale locks och okända externa resultat kan leda till dubbla ägare. Härdning ska bygga vidare på tidigare skydd utan att automatiskt frigöra resurser enbart efter tid.

### Tasks och beroenden

| Task | Leverans | Taskberoenden utöver epicens beroende | Prioritet |
| --- | --- | --- | --- |
| F-46 | Härda project epic och task locks över processgränser | E-11 | P0 |
| F-47 | Inför deadlines begränsade retries och strukturerade fel | F-46 | P0 |
| F-48 | Verifiera idempotens och Git skydd vid konkurrerande ändringar | F-47 | P0 |
| F-49 | Gör runtime och auditlogg tillräckliga för felsökning | F-48 | P1 |
| F-50 | Verifiera robust drift och dokumentera återställning | F-49 | P1 |

### Epicacceptans

- [x] **E-12.A1:** Flera konkurrerande processer kan inte äga samma project/epic/task eller mergea stale underlag.
- [x] **E-12.A2:** Timeouts, retries och okända svar leder till spårbar recovery eller Attention utan dubbel sidoeffekt.
- [x] **E-12.A3:** Operatören kan följa hela beslutskedjan och återställa bevarat arbete enligt verifierad runbook.

Epicen följer dessutom den gemensamma definitionen av Done. Acceptansen verifieras genom taskernas underlag och ett samlat prov av epicens resultat.

### Task F-46 Härda project epic och task locks över processgränser

**Epic/fas/prioritet:** E-12 / 12 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `831d353a-a683-452f-864d-823b5908cd85`.

**Levererad:** F-46 integrerades i E-12 genom `0d7f12e`.

**Källa:** A §§29–30, 46; W §§4, 8, 23, 40. **Berör:** Locks, SQLite, leases, claim/mergepolicy.

**Beroenden:** E-11. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Härda befintliga claims och reservationer för flera orchestratorprocesser. Implementera dokumenterad lockordning, ägartoken och säker återtagning efter avstämning. Skydda epicintegration och mainintegration med rätt granularitet.

**Resultat och kontrakt:** Project låser aktiv epic/Coordinator, epic låser integrationsägare/merge och task låser run/slot. Föråldrad ägare får inte fortsätta utföra skrivningar efter återtagning. Tidens gång ensam bevisar inte att en Worker eller Git-operation är inaktiv.

**Acceptans**

- [x] **F-46.A1:** Två processer som claimer samma project/epic/task får en enda giltig ägare.
- [x] **F-46.A2:** Processkrasch kan återställas utan att aktiv ägd runtime startas dubbelt.
- [x] **F-46.A3:** Gammal ägartoken och omvänd lockordning avvisas eller hanteras utan deadlock.

**Verifiering:** Sex processprov täcker konkurrerande ägare, controllerkrasch under Worker-start och Git-merge, utgången token, fork och omvänd låsordning. Alla tolv eftertester passerade på mergecommiten. [Granskning, kommandon och resultat](docs/reviews/F-46.md).

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

### Task F-47 Inför deadlines begränsade retries och strukturerade fel

**Epic/fas/prioritet:** E-12 / 12 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `cf9a3d67-b839-45a1-88ed-023369d7e3e5`.

**Levererad:** F-47 integrerades genom `1215c63` på E-12.

**Källa:** A §§7, 30, 46; W §§16, 22, 40. **Berör:** Adaptrar, processhantering, felkontrakt.

**Beroenden:** F-46. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Definiera tidsgränser för start, bekräftelse, tester, reviewtransport, Git och extern synk. Klassificera permanent fel, transient fel och okänt utfört resultat. Inför begränsade retries med fördröjning och observerbar eskalering.

**Resultat och kontrakt:** Återförsök av muterande steg kräver verifierad idempotens eller avstämning. Timeout stoppar inte per automatik en extern session och frigör inte en slot. Testprocesser och adapterprocesser får tydlig hantering för avbrytning och kvarvarande barnprocesser.

**Acceptans**

- [x] **F-47.A1:** Transienta läsfel återförsöks enligt budget medan permanenta policyfel inte loopar.
- [x] **F-47.A2:** Timeout efter möjlig sessionstart eller merge avstäms innan nytt muterande försök.
- [x] **F-47.A3:** Uttömd retrybudget ger strukturerat fel/Attention med operation, run och konkret nästa steg.

**Verifiering:** På Pi verifierades begränsad backoff, timeout under review, återläsning efter förlorat svar, processgruppens avslut och beständiga feldiagnoser. [Granskning och eftertester](docs/reviews/F-47.md).

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

### Task F-48 Verifiera idempotens och Git skydd vid konkurrerande ändringar

**Epic/fas/prioritet:** E-12 / 12 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `fc88a25c-6fdc-468d-a817-145b88ccec19`.

**Levererad:** F-48 integrerades i E-12 genom `193984f`.

**Källa:** A §§8–9, 27, 29–30, 46, 50; W §§23–25, 33, 40. **Berör:** Git Manager, operationer, roll/path/commitpolicy.

**Beroenden:** F-47. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Härda idempotensnycklar, branch/pathkontroller och commitvillkor i samtliga kritiska operationer. Prova ändrat HEAD mellan review och merge, främmande repository, osäkra paths, dubbla anrop och avbrott runt Git. Dokumentera gränser för externa manuella Gitändringar.

**Resultat och kontrakt:** Endast tilldelad roll/run kan utföra operationen. Förväntad HEAD kontrolleras precis vid skyddad ändring; förändring leder till ny verifiering. Ingen automatisk destructive reset, epic-konfliktlösning eller radering av osäkrat arbete. Externa skrivare ska upptäckas och stoppa berörd automation.

**Acceptans**

- [x] **F-48.A1:** Dubbla start/merge/resume/cleanup/synkanrop ger samma kända resultat utan dubbla sidoeffekter.
- [x] **F-48.A2:** HEAD-race, smutsigt worktree, symlink/path-avvikelse och fel merge-riktning stoppar osäker ändring.
- [x] **F-48.A3:** Worker och Integration kan inte få main-merge genom ändrade argument eller återanvänd ägartoken.

**Verifiering:** 19 riktade eftertester passerade på Pi. Git och SQLite verifierade konkurrerande ändringar, bevarat arbete och nekad mainleverans med fel roll eller utgången ägartoken. [Granskning, kommandon och provgränser](docs/reviews/F-48.md).

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

### Task F-49 Gör runtime och auditlogg tillräckliga för felsökning

**Epic/fas/prioritet:** E-12 / 12 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `a57a04a3-af85-4742-b93e-b4591906915a`.

**Levererad:** F-49 integrerades i E-12 via `63ff932`. [Granskning och eftertester](docs/reviews/F-49.md).

**Källa:** A §§32–33, 46; W §§16, 19–20, 30–33, 39. **Berör:** Strukturerade loggar, audit, MCP-status, export.

**Beroenden:** F-48. **Externa förutsättningar:** Inga utöver projektets grundförutsättningar.

**Arbetsinstruktion för Codex:** Utöka befintlig loggning med separat audit för val av epic, tasktilldelning, Attention, reviewbeslut, merge-SHA och epicgodkännande. Exponera status och väntande operationer för rätt roll; dokumentera retention och sanerad export för felsökning.

**Resultat och kontrakt:** Audit innehåller project/epic/task/run, aktör, operation, tid, relevanta commits och resultat. Credentials och råa hemligheter från prompts ska inte loggas. Runtime-logg förklarar felsituationer; beständiga beslut skrivs tillsammans med motsvarande state där möjligt.

**Acceptans**

- [x] **F-49.A1:** En provleverans kan följas från epicval till main-merge med alla review- och blockerarbeslut.
- [x] **F-49.A2:** Efter omstart finns audit och väntande synkskrivningar kvar med korrekta kopplingar.
- [x] **F-49.A3:** Sanerad export och runtime-status avslöjar inte testcredentials eller data från obehörigt projekt.

**Verifiering:** Granska tidslinje från verkligt prov och kontrollera sekretess med planterade testhemligheter.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

### Task F-50 Verifiera robust drift och dokumentera återställning

**Epic/fas/prioritet:** E-12 / 12 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `98fb1a30-c456-4e69-b45d-b0778dd84e66`.

**Levererad:** F-50 integrerades i E-12 via `1547c70`. [Matris, granskning och eftertester](docs/reviews/F-50.md).

**Källa:** A §§28–33, 45–50; W §§25–26, 33, 38–40. **Berör:** Drift/runbook, backup/restore, slutacceptans.

**Beroenden:** F-49. **Externa förutsättningar:** X-01, X-02 och X-03; vald driftmiljö och säker testbackup.

**Arbetsinstruktion för Codex:** Dokumentera installation, uppgradering, kontrollerat stopp, statebackup, retention, recovery och Attention. Verifiera återställning av SQLite tillsammans med nödvändiga Git/worktree- och runtimekopplingar. Kör slutlig MVP- och hardeningmatris med alla tidigare grindar.

**Resultat och kontrakt:** Backup tas konsistent vid pausad/kontrollerad state och beskriver SQLite/WAL om relevant, Git/worktrees och externa referenser. Credentials återställs separat. Förlorad extern session efter restore kan kräva Attention; backup får inte beskrivas som garanti att runtime alltid kan återupptas. Godkänd drift kräver E-11-avbrottsprov.

**Acceptans**

- [x] **F-50.A1:** Operatören kan följa runbook för start/stopp och återställning till verifierbar state utan förlorat committat arbete.
- [x] **F-50.A2:** Slutprov med tre tasks, två Workers, Attention, korrigering, main-merge och omstart uppfyller tidigare acceptans.
- [x] **F-50.A3:** Konkurrerande processer, nätfel och stale review stoppar osäker automation; kända begränsningar och återstående åtgärder är dokumenterade.

**Verifiering:** Praktiskt restoreprov och samlad riskbaserad acceptansmatris med versions- och miljöuppgifter.

**Leverans:** tillämpa den gemensamma taskdefinitionen av Done. Worker lämnar READY_FOR_REVIEW med commit och underlag; Integration-rollen registrerar review, merge-SHA och integrationsresultat innan Done.

## Epic E-13 Stabilisera och avsluta V1

**TeamPlayer Epic-ID:** `41825398-0a29-48ea-a359-36d1eacaad23`. **Kanban-status:** Done. **Beroende:** E-12. Bas `5aa08a2`. [PR #13 och 3/3 kriterier](docs/reviews/E-13-final.md). Merge `725d71671d15c4f3d9765aacf35e325d74482190`.

V1 avser ett repo med två Workers. För varje task gäller den manuella bootstrapen i AGENTS.md med separat GitAdapter-review. V2 ingår inte.

- [x] **E-13.A1** Pilotens tekniska avvikelser har verifierade skydd.
- [x] **E-13.A2** Provdata är säkrade och städningen kontrollerad.
- [x] **E-13.A3** Regression, PR, slutreview, main-merge och publicerad v1.0.0 kan verifieras och återställas.

### Task F-51 Dokumentera MANUAL-01 och pilotens avvikelser

**Epic/fas/prioritet:** E-13 / 13 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `0d67ea22-9e67-4519-b847-eb33deb61b53`.

Efter F-50. Jämför operatörsanteckningar, Git, slutprov och TeamPlayer. Beskriv manuella ingrepp och återstående risker utan rå sessionstext.

- [x] **F-51.A1** Lokal leverans och verifiering kan spåras.
- [x] **F-51.A2** Varje tekniskt problem har ett ansvarigt uppföljningssteg.
**READY_FOR_REVIEW → godkänd.** Task `111fd832bbc7e33ada2e61979fa2b21d54ad5464` mot epic `cb8ba021afbce2f0520299bb257e75399555acdc`. Merge `d4ead3f8118a69f32e7d1cc62f009283370d8d4e`. [Pilotrapport](docs/reviews/MANUAL-01.md), Git och unittest 22 + 8. Exit 0 på Pi.

### Task F-52 Lås Codex-runtime per installation

**Epic/fas/prioritet:** E-13 / 13 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `7bcbda90-605f-4210-8a76-200119e14345`.

Efter F-51. Isolera och verifiera den inbyggda Linux-klienten med SHA-256. Säkra start och återupptagning även om systemets Codex uppgraderas.

- [x] **F-52.A1** Isolerad start använder vald binär oberoende av global installation.
- [x] **F-52.A2** Felaktig binär eller hjälplänk stoppar start.
**READY_FOR_REVIEW → godkänd.** Task `130d89e5849f8d26dff6e3212f299c50aebab4de` mot epic `07574c3a9f7eb9ba94aaf9dbfff331b9941968ee`. Merge `1e899834224e2413d8a4c39e4e102107ae82b936`. uv run --locked pytest -q tests/{test_pin_codex,test_codex_execution,test_execution_stop_image}.py med HERDR_REAL_CODEX_BINARY gav 19 godkända. Herdr 0.9.5 i separat pane valde 0.174.0 trots global 0.177.4. Exit 0 på Pi.

### Task F-53 Förbered Worker-miljön automatiskt

**Epic/fas/prioritet:** E-13 / 13 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `00b1f226-db4f-4662-926a-d791c35846d0`.

Efter F-52. Förbered sandboxens monteringspunkter i registrerat Worker-worktree vid start och återförsök. Bevara befintliga data.

- [x] **F-53.A1** Tomt worktree behöver inga manuella kataloger.
- [x] **F-53.A2** Upprepning är säker och osäkra sökvägar nekas.
**READY_FOR_REVIEW → godkänd.** Task `0e3242ec419f9ec5643d340c374be1394a33e2f2` mot epic `db89e4967811b31f0d94c4303ac0a5065ab2d803`. Merge `a6a476ee9a3a920b536339c7195704ee137be325`. uv run --locked pytest -q tests/{test_pin_codex,test_codex_execution,test_execution_stop_image}.py med privat 0.174.0 gav 20 godkända inklusive bwrap, symlänk och resume. Exit 0 på Pi.

### Task F-54 Hantera commit före startkvittens

**Epic/fas/prioritet:** E-13 / 13 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `3aa8b003-2950-4e58-8020-b15a6233936e`.

Efter F-53. Skilj för tidig commit från obehörigt anrop. Säkerställ återförsök efter varaktig kvittens med oförändrad behörighetskontroll.

- [x] **F-54.A1** Ingen commit före verifierad start.
- [x] **F-54.A2** Samma uppdrag kan göra en enda commit efter kvittens.
**READY_FOR_REVIEW → godkänd.** Task `a7ae7d41ea9a3b8eac3d49056cd5a96e1f9fb3ce` mot epic `8534e070f6aaa52f432b2c0fc05c04f60954afe0`. Merge `58d3ea9a925cbc24588797196edbdc99d30cac3d`. uv run --locked pytest -q tests/{test_worker_commit,test_f41_native_composition}.py med urval early, registered_role, own_commit, metadata och worker_catalog gav 8 godkända. Verklig Git och SQLite med simulerad runtime. Exit 0 på Pi.

### Task F-55 Verifiera avslutade körningar och journalstatus

**Epic/fas/prioritet:** E-13 / 13 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `aa09a77f-19bb-4184-8c2e-1e7bfd14822e`.

Efter F-54. Jämför MANUAL-01 med audit och recovery. Särskilj passiv schemaläggning från ofärdiga operationer utan att skriva om pilotdata.

- [x] **F-55.A1** Avslutad leverans kan förklaras utan falskt larm.
- [x] **F-55.A2** Verkligt oklara operationer förblir synliga.
**READY_FOR_REVIEW → godkänd.** Task `3c58265da9fbb4beb550fa53de0847c39bb4493d` mot epic `ebbdca7ed383805e4ee6b99d9e535b89eed3c4a3`. Merge `3ac36a1a9bb3b8acfb9ddcc9c67bb2ce06d7faa6`. uv run --locked pytest -q tests/test_audit.py gav 2 godkända. export_audit för MANUAL-01 gav 49 beslut, 2 registreringar och 0 öppna effekter. SQLite oförändrad. Exit 0 på Pi.

### Task F-56 Arkivera provresultat och städa TeamPlayer

**Epic/fas/prioritet:** E-13 / 13 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `31ec43be-d571-4a25-8136-b543611018fb`.

Efter F-55. Säkra lokala provleveranser och boardhistorik. Identifiera och märk övergivna prov utan att fabricera Done eller påverka produktarbete.

- [x] **F-56.A1** Privat arkiv med kontrollsummor och verifierad återläsning finns.
- [x] **F-56.A2** Historiska prov är avgränsade från produktbackloggen.
**READY_FOR_REVIEW → godkänd.** Task `1430a435f07ba08553ac64c363b02ae7b67b0b49` mot epic `9253bcf744894599913a3d67bcf4813ee2970540`. Merge `f4160c9707c390eae63ba12ab2615391d138c7e2`. [Arkiv](docs/reviews/E-13-arkiv.md) verifierat genom sha256sum -c pilots.sha256 board.sha256, två kloner, 30 pilottester och återläsning av 30 prov-epics. Exit 0 på Pi.

### Task F-57 Städa integrerade worktrees och gamla testmiljöer

**Epic/fas/prioritet:** E-13 / 13 / P1. **Kanban-status:** Done. **TeamPlayer Task-ID:** `c5becda8-62df-488c-9330-693298b24b80`.

Efter F-56. Kontrollera ägare, ändringar, processer och mergehistorik. Säkerhetskopiera före städning. Redovisa undantag.

- [x] **F-57.A1** Endast inaktiva och säkrade resurser tas bort.
- [x] **F-57.A2** Efterkontroll bekräftar kvarvarande resurser och Git-historik.
**READY_FOR_REVIEW → godkänd.** Task `ad6710c8a5d4423d3ed5980c866165d4f6dcb0bd` mot epic `bb0e0bcb03b0237174d3a99e2165fd2379201070`. Merge `edd8026b86c6611568707fb27663b0b9de05adb6`. [Städprotokoll](docs/reviews/E-13-arkiv.md) för 62 arbetsytor. git fsck --connectivity-only --no-dangling samt kontroll av branchlista och old.bundle godkända. Exit 0 på Pi.

### Task F-58 Dokumentera V1 och kör regression

**Epic/fas/prioritet:** E-13 / 13 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `f5b43d50-f8d9-4890-afc0-674c13720b13`.

Efter F-57. Dokumentera drift, avgränsningar och reproducerbar kontroll. Kör låst testsvit och statiska kontroller på Pi.

- [x] **F-58.A1** Operatören kan följa V1-instruktionerna.
- [x] **F-58.A2** Regressionsresultat och eventuella begränsningar redovisas.
**READY_FOR_REVIEW → godkänd.** Task `0b682455ee8868c8b77b31311b2388ee1276f3a1` mot epic `2ec13ead5bbf257ce7760cc3baa759176f1578e2`. Merge `0d69477f0d59c3220bc5a1bb0f5968d2bbc344f3`. [Regression](docs/recovery/V1.md) med uv run --locked pytest, 1 297 godkända efter två rättade prov och omkörningar. Ruff, länkar och 8 eftertester godkända. Exit 0 på Pi.

### Task F-59 Förbered officiell V1-release och återställningspunkt

**Epic/fas/prioritet:** E-13 / 13 / P0. **Kanban-status:** Done. **TeamPlayer Task-ID:** `137ee4bf-dfa9-4364-81c4-ca21edf7f073`.

Efter F-58. Versionssätt paket, verifiera bygge och återläsning. Publicera tagg och artefakter först från verifierad main vid E-13:s slutleverans.

- [x] **F-59.A1** Paketet har version 1.0.0 och kan installeras isolerat.
- [x] **F-59.A2** Releaseunderlag och provad återställningsväg finns.
**READY_FOR_REVIEW → godkänd.** Task `0d0e7f111ad613eedc345219c225e469e87c20d3` mot epic `06b45256b02df1fc16e86e9d257a58579639df87`. Merge `d935de10623eb15ca54be9987793f8f64579de82`. uv build --offline, isolerad wheel, SHA256SUMS samt uv run --locked pytest -q tests/test_mcp.py gav 12 godkända. Återläsning av pre-v1.bundle och CLI --check godkända. Exit 0 på Pi.

## Kravtäckning

Tabellen kopplar tvärgående krav till leveranser. Samtliga faser 1–13 täcks av motsvarande epic.

| Kravområde | Kravkälla | Leveranser |
| --- | --- | --- |
| Deterministisk orchestrator och lokalt MCP | A §§2, 4–5, 50; W §§4, 40 | F-01, F-04, F-15, F-35, F-38 |
| EpicRun, TaskRun, Review och interna tillstånd | A §§11–16; W §§35–37 | F-02–F-03, F-16, F-20, F-39 |
| Git, worktrees, synk och merge | A §§8–10, 27, 36; W §§3–4, 23–26, 33 | F-05–F-09, F-18, F-21, F-40, F-48 |
| Herdr/Codex-livscykel och Worker-policy | A §§7, 19–20, 31, 37–38; W §§10–12, 19, 38 | F-10–F-17 |
| Taskreview, feedback och Done | A §§20–22, 39; W §§20–25 | F-18–F-22 |
| TeamPlayer-läsning, status och ansvar | A §§6, 16, 40; W §§5, 9, 13–18, 39 | F-23–F-26 |
| Två Workers och beroenden | A §§17–18, 41; W §§8–10, 27–28 | F-27–F-30 |
| Attention, parkering och samma-session-resume | A §§23, 42; W §§16–18, 22 | F-31–F-33 |
| Långlivad Integration Agent och epicöverlämning | A §§4.2, 24, 43; W §§7, 29–30 | F-34–F-37 |
| Coordinator, slutreview, korrigering och nästa epic | A §§4.1, 25–27, 44; W §§5–6, 30–34 | F-38–F-41 |
| Recovery vid alla angivna avbrott | A §§28, 45; W §§17–18, 38–40 | F-42–F-45 |
| Locks, idempotens, deadlines, retries och skydd | A §§29–30, 46; W §§23–25, 33, 40 | F-15, F-25, F-28, F-46–F-48 |
| Runtime-/auditlogg och operatörsunderlag | A §§32–33, 46; W §§19–20, 30–33 | F-01, F-02, F-49–F-50 |
| MVP och första kompletta scenario | A §§47–48; W §§41–42 | F-30, F-33, F-37, F-41, F-50 |

## Nästa steg

E-03 är Done efter PR #3/main-merge 0395728 och 262 sluttester. Fortsätt direkt E-04/F-14 från uppdaterad main. Leveransordningen är oförändrad.

## Kanbanöversikt

**TeamPlayer avstämt 2026-12-15.** E-01–E-13 och F-01–F-59 är Done. [PR #13](https://github.com/johanLstang/HerdrCoordinator/pull/13) mergades till `725d716`. [Release v1.0.0](https://github.com/johanLstang/HerdrCoordinator/releases/tag/v1.0.0) · [Slutverifiering](docs/reviews/E-13-final.md).

| Ordning | ID | Typ | Namn | Epic | Fas | TeamPlayer-ID | Prioritet | Kanban-status | Körbar | Verifierat | Beroende eller blockerare | Nästa steg |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | E-01 | Epic | Starta orchestratorn och bevara körningarnas tillstånd | — | 1 | 0da5c7c4-6e29-475e-aeb6-ce887f3864db | P0 | Done | — | 3/3 | Inget | PR #1, main-merge 9cafb75 och 64 sluttester passerar; fortsätt E-02/F-05. |
| 2 | F-01 | Task/feature | Starta ett konfigurerbart Python-projekt | E-01 | 1 | 9bc95f85-f05d-4842-b517-c1f8132c49ab | P0 | Done | — | 3/3 | Inget | Integrerad i E-01 via 7dc5d80; fortsätt med F-02. |
| 3 | F-02 | Task/feature | Spara runs och reviewhistorik i SQLite | E-01 | 1 | b555e011-5e55-4cae-8d14-9cdd57725e5c | P0 | Done | — | 3/3 | F-01 | Integrerad via 8e29ef2; fortsätt med F-03. |
| 4 | F-03 | Task/feature | Validera task och epic genom explicita tillstånd | E-01 | 1 | 6ca76316-bff1-40e6-b57d-dd6407e449dd | P0 | Done | — | 3/3 | F-02 | Integrerad via 904a022; fortsätt med F-04. |
| 5 | F-04 | Task/feature | Exponera lokala MCP-kontrakt med betrodda roller | E-01 | 1 | 96cc0f5f-e737-4a19-897f-2419f690b2e0 | P0 | Done | — | 3/3 | F-03 | Integrerad via d37fcfd; E-01 slutgranskas. |
| 6 | E-02 | Epic | Isolera och integrera arbete genom Git worktrees | — | 2 | 225cca70-7f09-4313-a020-52c8b0b7b069 | P0 | Done | — | 3/3 | E-01 Done på main | PR #2, main-merge 9beaf34 och 187 sluttester passerar; fortsätt E-03/F-10. |
| 7 | F-05 | Task/feature | Skapa och återfinn epic och task worktrees | E-02 | 2 | 9974ec4e-453c-4498-8994-f14e119c6e2d | P0 | Done | — | 3/3 | E-01 | Granskad och integrerad via 5efca19; 88 integrationstester passerar. Fortsätt F-06. |
| 8 | F-06 | Task/feature | Leverera diff och aktuella Git fakta för granskning | E-02 | 2 | 56e322eb-8902-4e39-92f0-66ed47224ee7 | P0 | Done | — | 3/3 | E-01, F-05 | Granskad och integrerad via aa373bd; 119 integrationstester passerar. Fortsätt F-07. |
| 9 | F-07 | Task/feature | Synkronisera task mot epic och integrera granskad task | E-02 | 2 | 4bc70580-208a-4c06-a18a-2adce002a5f7 | P0 | Done | — | 3/3 | E-01, F-06 | Granskad och integrerad via a6a5953; 141 tester passerar. Fortsätt F-08. |
| 10 | F-08 | Task/feature | Integrera godkänd epic till aktuell main | E-02 | 2 | a9c700e9-6200-4aa7-a19f-3b1535270e57 | P0 | Done | — | 3/3 | E-01, F-07 | Granskad och integrerad via 1d6e2be; 163 tester passerar. Fortsätt F-09. |
| 11 | F-09 | Task/feature | Avsluta Git resurser efter verifierad leverans | E-02 | 2 | 96091ef5-be75-4d81-af5f-ffceda85b50c | P0 | Done | — | 3/3 | E-01, F-07, F-08 | Granskad och integrerad via 65097a8; 187 tester passerar. E-02 slutgranskas. |
| 12 | E-03 | Epic | Starta och återanslut agentruntime genom Herdr | — | 3 | 3b52b7d6-7527-4d44-a873-238f26067246 | P1 | Done | — | 3/3 | E-02 Done på main | PR #3/main 0395728 och 262 sluttester passerar; fortsätt E-04/F-14. |
| 13 | F-10 | Task/feature | Verifiera Herdr och Codex gränssnitt | E-03 | 3 | fd25939b-3ae9-4215-8edc-dd3415a696b5 | P1 | Done | — | 3/3 | E-02, X-01 | Granskad/integrerad via 7dfc54b; dokument-/provlänkkontroller passerar. Fortsätt F-11. |
| 14 | F-11 | Task/feature | Skapa workspace och starta Codex i rätt worktree | E-03 | 3 | 784fbbcf-dcf5-475d-940f-bb4039cf40fe | P1 | Done | — | 3/3 | E-02, F-10, X-01 | Granskad/integrerad via 4c9956ac; 213 sluttester passerar. Fortsätt F-12. |
| 15 | F-12 | Task/feature | Skicka uppdrag och observera start och status | E-03 | 3 | 8f1c732d-8ada-4e39-b2f1-b140f2795517 | P1 | Done | — | 3/3 | E-02, F-11, X-01 | Granskad/integrerad via 06d64898; 240 sluttester passerar. |
| 16 | F-13 | Task/feature | Återanslut och stoppa registrerad runtime | E-03 | 3 | 83a64bd8-6bfd-4988-82dd-40f3aca590a5 | P1 | Done | — | 3/3 | E-02, F-12, X-01 | Granskad/integrerad via 1a16aea9; 262 sluttester passerar. |
| 17 | E-04 | Epic | Låt en Worker leverera en verifierbar task | — | 4 | 242ffa18-da4e-4496-8e9f-c4c1b4d8315c | P1 | Done | Ja | 3/3 | E-03 Done på main | PR #4/main56c5aff; 365 sluttester/gates, egenacceptans3/3 och TeamPlayer Done. |
| 18 | F-14 | Task/feature | Beskriv ett Worker uppdrag och rapportkontrakt | E-04 | 4 | 10bfff5f-ba3a-4f10-8510-f8578da7a747 | P1 | Done | — | 3/3 | E-03 | Granskad/integrerad via 258010c5; 297 regressionstester passerar. |
| 19 | F-15 | Task/feature | Starta en explicit task med en Worker | E-04 | 4 | 1d8feb08-94fe-42a1-a2ca-fefba83cc40d | P0 | Done | — | 3/3 | E-03, F-14 | Granskad/integrerad via a61f181d; 329 regressionstester passerar. |
| 20 | F-16 | Task/feature | Verifiera Worker rapport mot committat arbete | E-04 | 4 | 472fbfc1-4e51-4eba-bfbe-490edb090546 | P0 | Done | — | 3/3 | E-03, F-15 | Granskad/integrerad via 575c8efa; 361 regressionstester passerar. |
| 21 | F-17 | Task/feature | Verifiera en verklig Worker leverans | E-04 | 4 | 9ae60f57-9194-4bf8-8763-d56cddfdc868 | P1 | Done | Ja | 3/3 | E-03, F-16, X-01 | APPROVED 7e0f8bb mot a73db1d; merge fe3eb71; 365 tester och gates; verkligt Worker/policyprov. F38 runtimegate dokumenterad. |
| 22 | E-05 | Epic | Granska korrigera och integrera en task | — | 5 | 9d4ff24d-71a6-4e02-9498-bbbaee7e1db8 | P1 | Done | Nej | 3/3 | E-04 Done på main | PR#5/main9d16c7f, slutverifierad; docs/reviews/E-05.md. |
| 23 | F-18 | Task/feature | Bygg komplett reviewkontext från aktuell epic | E-05 | 5 | 6dfd789c-25d6-465b-bb75-a81e4b5d4a34 | P0 | Done | Nej | 3/3 | E-04 | Review 2129e00, merge b2410b7, 397 passed (380.33 s); se docs/reviews/F-18.md. |
| 24 | F-19 | Task/feature | Återför konkret reviewfeedback till samma Worker | E-05 | 5 | 9deec5f8-e93d-4b71-9996-956049931e18 | P1 | Done | Nej | 3/3 | E-04, F-18, X-01 | Review a049fef, merge 22ea85d, 424 passed (460.14 s); native fix/prov och docs/reviews/F-19.md. |
| 25 | F-20 | Task/feature | Bind taskgodkännande till granskat underlag | E-05 | 5 | 5de9046f-4c8b-4f69-ae12-33fc5d213df3 | P0 | Done | Nej | 3/3 | E-04, F-19 | Review e7e917c, merge 9d6cadb, 445 passed (540.48 s); docs/reviews/F-20.md. |
| 26 | F-21 | Task/feature | Sätt task Done efter merge och integrationstester | E-05 | 5 | e931598a-4fa5-488e-aeea-0db91a570bdd | P0 | Done | Nej | 3/3 | E-04, F-20 | Review 9a064d0, merge 4486d10, 469 passed (957.77 s), exit0; docs/reviews/F-21.md. |
| 27 | F-22 | Task/feature | Verifiera review och fix till integrerad task | E-05 | 5 | 875b4e3d-e3de-40ae-bb76-6aee5e8705c2 | P1 | Done | Nej | 3/3 | E-04, F-21, X-01 | Review7f5b148/merge944f865, nativeflow +test23,10CLIpass; docs/reviews/F-22.md. |
| 28 | E-06 | Epic | Spegla arbetsflödet i TeamPlayer | — | 6 | e779c93c-7f75-43e0-97ed-53373bb0fd66 | P1 | Done | Nej | 3/3 | E-05 Done på main | PR#6/main54e346d;588aggregate/205final PASS; docs/reviews/E-06.md. |
| 29 | F-23 | Task/feature | Verifiera TeamPlayer projekt och MCP kontrakt | E-06 | 6 | 6dd3f8a2-cfcf-4483-a124-944804a5f65f | P1 | Done | Nej | 3/3 | E-05, X-02 | Review8bc2517/merge173b7f6;23tests8.24s/nativeMCP PASS; docs/reviews/F-23.md. |
| 30 | F-24 | Task/feature | Läs epics tasks och beroenden till domänmodellen | E-06 | 6 | 7a9a311f-5f20-4247-9ef7-a5e5c57e39bc | P1 | Done | Nej | 3/3 | E-05, F-23, X-02 | Review4692b8e/mergeeef679e;113tests14.01s +nativeReaderPASS; docs/reviews/F-24.md. |
| 31 | F-25 | Task/feature | Synkronisera status och kommentarer utan nya sidoeffekter | E-06 | 6 | 7ab4a0ac-405d-4905-bc46-a2d5f0431c86 | P0 | Done | Nej | 3/3 | E-05, F-24, X-02 | Review589631e/slutmergede46d0f;204tests+12alias83.58s/nativePASS; docs/reviews/F-25.md. |
| 32 | F-26 | Task/feature | Verifiera TeamPlayer kopplingen på en testepic | E-06 | 6 | 1626d7a9-387d-47cd-b20b-86cb2a9f0613 | P1 | Done | Nej | 3/3 | E-05, F-25, X-01, X-02 | Review918bb1d/merge6d6ebd9;nativeflöde/stängtMCP/20CLI6.98s PASS; docs/reviews/F-26.md. |
| 33 | E-07 | Epic | Genomför beroendestyrda tasks med två Workers | — | 7 | 75285fe5-e9bb-46ea-b5fd-19135c40166d | P1 | Done | Nej | 3/3 | E-06 Done på main | PR7/main9ff5eb8;692 samlade/119 sluttester PASS; docs/reviews/E-07.md. |
| 34 | F-27 | Task/feature | Välj endast körbara tasks i rätt beroendeordning | E-07 | 7 | 8c9e5322-28c7-4310-b444-4c3a843fb671 | P0 | Done | Nej | 3/3 | E-06 | Reviewa815f1b/merge161d3f5;172tests145.70s PASS; docs/reviews/F-27.md. |
| 35 | F-28 | Task/feature | Reservera högst två aktiva Worker slots | E-07 | 7 | 3f47197b-324f-4b02-87a7-759fc22620ce | P0 | Done | Nej | 3/3 | E-06, F-27 | Ursprunglig review/merge+CLI-korrektion7a08f25/merge9ab9252/15PASS; docs/reviews/F-28.md. |
| 36 | F-29 | Task/feature | Driv scheduling och serialisera taskintegration | E-07 | 7 | 56b76e54-d870-452a-a477-4d4d4177260f | P1 | Done | Nej | 3/3 | E-06, F-28 | Review6b59c3a/merge66f381e;103 PASS; docs/reviews/F-29.md. |
| 37 | F-30 | Task/feature | Verifiera tre tasks med två parallella Workers | E-07 | 7 | 5618ec4b-f817-4789-b45c-284e29199936 | P1 | Done | Nej | 3/3 | E-06, F-29, X-01, X-02 | Review1ad07aa/mergef267306;122PASS; native15overlap/max2/treDone; docs/reviews/F-30.md. |
| 38 | E-08 | Epic | Parkera blockerade tasks och återuppta samma arbete | — | 8 | dc637987-8dce-49ef-a178-7ed819ce6db7 | P1 | Done | Nej | 3/3 | E-07 Done på main | PR8 MERGED/main9f9b9c6;773 samlade+128 sluttester/gates/3acceptans PASS; TeamPlayerDone12/status+text synkade (servertrim). |
| 39 | F-31 | Task/feature | Registrera blockerare och parkera Worker säkert | E-08 | 8 | 26abd83e-7e41-4a41-9524-c827011cbe1e | P0 | Done | Nej | 3/3 | E-07, X-01, X-02 | APPROVED7711a6f→4a4ebe1, merge83b8495;32 eftertester/gates/native park/replay PASS; TeamPlayerDone6. |
| 40 | F-32 | Task/feature | Återuppta Attention med sparat beslut och ledig slot | E-08 | 8 | 41cb49c7-c172-4182-8d17-8ba2e255f07a | P0 | Done | Nej | 3/3 | E-07, F-31, X-01, X-02 | APPROVEDb749663→fa400198, merge04fb88ea;37 eftertester/gates/native input/ACK/replay+fixtureDone PASS; TeamPlayerDone7. |
| 41 | F-33 | Task/feature | Verifiera att Attention inte stoppar andra tasks | E-08 | 8 | f7a0c038-4f49-48d0-ba09-fbca7bfe0e92 | P1 | Done | Nej | 3/3 | E-07, F-32, X-01, X-02 | APPROVED73a9f9a→afc71c7, merge20a692b;51 eftertester/gates/native fullslots+treDone PASS; TeamPlayerDone7. |
| 42 | E-09 | Epic | Låt en långlivad Integration Agent driva en epic | — | 9 | fd79802a-93dd-4b77-b4b4-71ba93060ad6 | P1 | Done | Nej | 3/3 | E-08 Done på main | Done11; PR9 merged/main3566f263, APPROVED52b5536d/full57diff f5ee9b08; source892/postmain3/alla grindar PASS. F34–37 Done/User105. F38 nästa kandidat. |
| 43 | F-34 | Task/feature | Starta en enda långlivad Integration Agent per epic | E-09 | 9 | 678fb877-d9c7-4d07-a182-9ee79cc0cbdc | P0 | Done | Nej | 3/3 | E-08, X-01, X-02 | APPROVEDe8b2dc2→73f6476, merge969de88d/134 eftertester/gates/native single-session/reopen/SDK PASS; TeamPlayerDone6. |
| 44 | F-35 | Task/feature | Låt Integration Agent styra tasks genom verktyg | E-09 | 9 | 7f990cb9-be35-485f-a9bc-a3ff468de448 | P1 | Done | Nej | 3/3 | E-08, F-34, X-01, X-02 | Done26/User105; native3 tasks/max2/review-fix/Attention-samma-SID/refill verifierade. Bootstrap review cc0252a, no-ff caefaff2, source39/post39 PASS samt gates. E09 Active0/3; F36 nästa. |
| 45 | F-36 | Task/feature | Verifiera epicen och lämna komplett reviewunderlag | E-09 | 9 | e8e489aa-0235-436a-adc0-4c61703dab9e | P0 | Done | Nej | 3/3 | E-08, F-35 | Done8/User105; APPROVED0f67b82/full14-file diff5ec8e62b; no-ff93a6e6d/source104/post14/gates PASS. E09 Active0/3; F37 nästa. |
| 46 | F-37 | Task/feature | Verifiera en epic styrd av Integration Agent | E-09 | 9 | b8e3bd6d-2287-447a-9f48-bb7863101cd6 | P1 | Done | Nej | 3/3 | E-08, F-36, X-01, X-02 | Done12/User105; fullreview98a6ed16/diff912ad99d, no-ff73bca342; native3 DONE/max2/samma-SID-input-fix/F36 EPIC_READY och efterkontroller PASS. |
| 47 | E-10 | Epic | Slutgranska integrera och välj nästa epic med Coordinator | — | 10 | 559a4c95-3282-4b4b-a30f-97f9d0dbbaea | P1 | Done | Nej | 3/3 | E-09 Done på main | PR10/merge55563d2; main31 PASS129.60s, ruff/build/CLI/91pins/wheel PASS. TeamPlayer Done14/synkad, kriterier3/3. |
| 48 | F-38 | Task/feature | Välj och claima nästa epic med Coordinator | E-10 | 10 | 64b97b6e-2251-4964-9b67-f67d709de9bf | P0 | Done | Nej | 3/3 | E-09, X-01, X-02 | Granskad9fc0c830; mergee02a84db; post121 PASS; native WAIT/stopp. |
| 49 | F-39 | Task/feature | Slutgranska epic och återför korrigeringskrav | E-10 | 10 | 0657116a-4cf9-483f-aa9f-57612d7cee39 | P1 | Done | Nej | 3/3 | E-09, F-38, X-02 | Granskad04fe7939; mergea388e6b4; post100 PASS; faktiskt native före/efter/stopp. |
| 50 | F-40 | Task/feature | Integrera epic och fortsätt efter slutverifiering | E-10 | 10 | 4073e26d-b095-47e3-99a6-7704f757f485 | P0 | Done | Ja | 3/3 | E-09, F-39 | Granskad44cb0ef/no-ff f4d6621;35 eftertester PASS1263.82s. Native6aab460/repeat/stopp/test/Done verifierade; generell gate kvar inför F41. |
| 51 | F-41 | Task/feature | Verifiera första kompletta autonoma epicflödet | E-10 | 10 | dc32d701-aca3-4f3d-a0fa-8a8e0e5457bb | P1 | Done | Nej | 3/3 | E-09, F-40, X-01, X-02 | Granskad7bd9c19/no-ff21b60d7; post6 PASS127.50s, runtime/migration25 PASS5.58s. R18 två nativeleveranser/fem Done; alla agenter STOPPED. |
| 52 | E-11 | Epic | Återhämta körningar efter avbrott och omstart | — | 11 | c1a21c17-3fcf-4f15-800d-c69f61d07df8 | P1 | Done | — | 3/3 | E-10 Done på main | PR #11, main-merge d955180. 80 samlade återhämtningstester och 9 eftertester på main passerade. [Slutverifiering](docs/reviews/E-11-final.md). |
| 53 | F-42 | Task/feature | Stäm av SQLite Git Herdr och TeamPlayer vid start | E-11 | 11 | 995ac9d9-31d6-4e87-ba5b-d8524fb2b298 | P0 | Done | Klar | 3/3 | E-10 | Done9/User105; granskad94f023d→E11 cf37091,32 eftertester/Ruff/build/CLI/wheel79+sex policies/86 pins PASS. F43 NeedsApproval5; inget ytterligare F42-arbete. |
| 54 | F-43 | Task/feature | Återuppta verifierade sessioner och parkerade tasks | E-11 | 11 | bb3488c7-5c64-48ac-b105-72036fda275e | P0 | Done | Ja | 3/3 | E-10, F-42, X-01, X-02 | Done11; review6cf4782/no-ff9dba975/21 eftertester PASS; se slutreview. |
| 55 | F-44 | Task/feature | Återställ halvfärdiga starter merges och synkskrivningar | E-11 | 11 | 6c45d324-00ea-473e-822b-9d31947efc75 | P0 | Done | Ja | 3/3 | E-10, F-43 | Done8; reviewa4c09df/no-ff18415ef/12 eftertester PASS; se slutreview. |
| 56 | F-45 | Task/feature | Verifiera återhämtning genom avsiktliga avbrott | E-11 | 11 | da58688a-6542-49f4-be40-8df908a08ee0 | P1 | Done | — | 3/3 | E-10, F-44, X-01, X-02, X-03 | F45.A1–A3 verifierade. Task c80acd5 mot E11 8cdbcf4, merge 1cfc5f6 och verifierad korrigeringsmerge 5d7f917. [Granskning och eftertester](docs/reviews/F-45.md). |
| 57 | E-12 | Epic | Härda orchestrering och gör drift spårbar | — | 12 | be200a7c-4dad-47a1-a785-e25e84903124 | P0 | Done | — | 3/3 | E-11 Done på main | PR #12, main-merge da7e053. [Slutverifiering](docs/reviews/E-12-final.md). |
| 58 | F-46 | Task/feature | Härda project epic och task locks över processgränser | E-12 | 12 | 831d353a-a683-452f-864d-823b5908cd85 | P0 | Done | — | 3/3 | E-11 | Integrerad i E-12 via 0d7f12e. Tolv eftertester passerade. |
| 59 | F-47 | Task/feature | Inför deadlines begränsade retries och strukturerade fel | E-12 | 12 | cf9a3d67-b839-45a1-88ed-023369d7e3e5 | P0 | Done | — | 3/3 | E-11, F-46 | Integrerad via 1215c63. Sjutton eftertester godkända. |
| 60 | F-48 | Task/feature | Verifiera idempotens och Git skydd vid konkurrerande ändringar | E-12 | 12 | fc88a25c-6fdc-468d-a817-145b88ccec19 | P0 | Done | — | 3/3 | E-11, F-47 | Integrerad via 193984f. 19 godkända eftertester. |
| 61 | F-49 | Task/feature | Gör runtime och auditlogg tillräckliga för felsökning | E-12 | 12 | a57a04a3-af85-4742-b93e-b4591906915a | P1 | Done | — | 3/3 | E-11, F-48 | Integrerad via 63ff932. 14 eftertester och R5-audit godkända. |
| 62 | F-50 | Task/feature | Verifiera robust drift och dokumentera återställning | E-12 | 12 | 98fb1a30-c456-4e69-b45d-b0778dd84e66 | P1 | Done | — | 3/3 | E-11, F-49, X-01, X-02, X-03 | Integrerad via 1547c70. Restore, samlad matris och 12 eftertester godkända. |
| 63 | E-13 | Epic | Stabilisera och avsluta V1 | — | 13 | 41825398-0a29-48ea-a359-36d1eacaad23 | P0 | Done | — | 3/3 | E-12 | PR #13, merge 725d716, v1.0.0 verifierad. |
| 64 | F-51 | Task/feature | Dokumentera MANUAL-01 och pilotens avvikelser | E-13 | 13 | 0d67ea22-9e67-4519-b847-eb33deb61b53 | P0 | Done | — | 2/2 | F-50 | Granskad och integrerad i d4ead3f8 |
| 65 | F-52 | Task/feature | Lås Codex-runtime per installation | E-13 | 13 | 7bcbda90-605f-4210-8a76-200119e14345 | P0 | Done | — | 2/2 | F-51 | Granskad och integrerad i 1e899834 |
| 66 | F-53 | Task/feature | Förbered Worker-miljön automatiskt | E-13 | 13 | 00b1f226-db4f-4662-926a-d791c35846d0 | P0 | Done | — | 2/2 | F-52 | Granskad och integrerad i a6a476ee |
| 67 | F-54 | Task/feature | Hantera commit före startkvittens | E-13 | 13 | 3aa8b003-2950-4e58-8020-b15a6233936e | P0 | Done | — | 2/2 | F-53 | Granskad och integrerad i 58d3ea9a |
| 68 | F-55 | Task/feature | Verifiera avslutade körningar och journalstatus | E-13 | 13 | aa09a77f-19bb-4184-8c2e-1e7bfd14822e | P1 | Done | — | 2/2 | F-54 | Granskad och integrerad i 3ac36a1a |
| 69 | F-56 | Task/feature | Arkivera provresultat och städa TeamPlayer | E-13 | 13 | 31ec43be-d571-4a25-8136-b543611018fb | P1 | Done | — | 2/2 | F-55 | Granskad och integrerad i f4160c97 |
| 70 | F-57 | Task/feature | Städa integrerade worktrees och gamla testmiljöer | E-13 | 13 | c5becda8-62df-488c-9330-693298b24b80 | P1 | Done | — | 2/2 | F-56 | Granskad och integrerad i edd8026b |
| 71 | F-58 | Task/feature | Dokumentera V1 och kör regression | E-13 | 13 | f5b43d50-f8d9-4890-afc0-674c13720b13 | P0 | Done | — | 2/2 | F-57 | Granskad och integrerad i 0d69477f |
| 72 | F-59 | Task/feature | Förbered officiell V1-release och återställningspunkt | E-13 | 13 | 137ee4bf-dfa9-4364-81c4-ca21edf7f073 | P0 | Done | — | 2/2 | F-58 | Granskad och integrerad i d935de10 |
