# Instruktioner för HerdrCoordinator

## Arbetsmodell och källor

Utveckla HerdrCoordinator en feature/task i taget. TeamPlayer styr aktuell status och tilldelning. [Backlog.md](Backlog.md) är ingången till backloggen och bevarar V1. [Backlog-V2.md](Backlog-V2.md) styr scope, ordning, beroenden, acceptanskriterier och Kanban för E-14–E-22. Följ [Utvecklingsprocess.md](Utvecklingsprocess.md) för hela arbetsgången.

Läs dessutom [Epic och Feature Guide](Epic%26Feature%20Guide.md), [Herdr_Workflow.md](Herdr_Workflow.md) och relevanta avsnitt i [arkitekturplanen](Arkitektur%20och%20implementationsplan%20%E2%80%93%20Herdr%20-Codex%20Multi-Agent%20Workflow.md). Läs [Implementationsplan-V2.md](Implementationsplan-V2.md) för V2. V1 använder separat Integration-agent och högst två Workers. V2:s mål är en Coordinator, tre Workers och en intern integrationstjänst. Behåll utvecklingsrollerna nedan. Prova samtidighet i avgränsade produktkörningar och starta inga parallella implementationstasks.

Läs närmaste underordnade AGENTS.md innan filer där ändras: [src/AGENTS.md](src/AGENTS.md), [tests/AGENTS.md](tests/AGENTS.md) och [prompts/AGENTS.md](prompts/AGENTS.md). Användarens aktuella instruktioner styr uppdraget; dokumentera nödvändiga förändringar av projektregler så att underlagen stämmer överens.

## TeamPlayer och identitet

- Projekt: **HerdrCoordinator**, projekt-ID `d2ee4c75-7b80-465f-83ac-1750854a8e80`.
- Utförare: **blitterbot@gmail.com**, verifierat användar-ID `105f26a7-0648-438d-94fd-3260ac3af4ee`.
- V1 omfattar E-01–E-13 och F-01–F-59. V2 omfattar E-14–E-22 och F-60–F-86. Använd UUID från respektive backlogg i MCP-anrop. Filtrera arkiverade epics och tasks före urval. Även `list_tasks` kan returnera arkiverade kort.
- Första V2-kandidat är **F-60**, task-ID `5c1ea45a-027b-4c7a-9759-1192e1ff2095`, under E-14, epic-ID `58e2c764-bc5c-42a2-97da-6ccb3da94a49`.

Vid start av implementationsarbete: kör `list_projects` och `get_me`, verifiera projektets namn, ID och Write-åtkomst samt autentiserat konto. Läs sedan `list_epics` och `list_tasks` för detta projekt. Kontrollera `executionOwnerKind=User` och `responsibleUserId=get_me.userId` för vald task; ett äldre `responsibleAgentId` är inte bevis för aktuell utförartilldelning.

Board epics har `status` och `version` i `list_epics`, men saknar eget utförarfält. Coordinator ansvarar för epicstatus i TeamPlayer och backloggen. Använd `update_epic_status(projectId, epicId, version, status)` med färsk version från `list_epics`; API-mappningen är Pending → Planned, InProgress → Active och Done → Done. Kontrollera serverns aktuella verktygskatalog om sessionens MCP-lista saknar verktyget. Ändra inte andra projekt eller skapa ersättningstasks för att dölja ett felaktigt ID.

## Välj och plocka en task

1. Stäm av TeamPlayer mot backloggens Kanban. Återuppta först redan pågående eget arbete om det finns. Välj annars nästa Planned-task i backloggens ordning och implementationsfas 1–22, inom användaruppdragets omfattning.
2. Läs taskbeskrivning, arbetsinstruktion, acceptans, källor och externa villkor. Beroenden inom epicen ska vara granskade och mergade till epic-branchen. Föregående epic ska vara verifierad och mergad till main.
3. Dokumentera blockerare och skäl till ändrad ordning i backloggen och TeamPlayers tasktext innan en senare oberoende task väljs. Åsidosätt inte beroenden med en statusändring.
4. Förbered rätt branch/worktree. Hämta sedan `get_task` med aktuell version och kontrollera tilldelning och beroenden igen.
5. Före kodändring: uppdatera `Pending` till `InProgress` via `update_task_status` med aktuell version och konkret statusReason. Kontrollera svaret och sätt feature- och Kanbanstatus till `Active` i backloggen. Vid versionskonflikt: läs om tasken och bedöm förändringen innan nytt försök.

En begäran om dokumentation, planering eller instruktioner startar ingen implementationsfeature. Ändra taskstatus först när motsvarande implementationsarbete verkligen startar.

## Branches worktrees och roller

- Epicen har `feature/epic-<epic-id>` från aktuell main, exempelvis `feature/epic-e01`, i eget worktree. Dess samlade leverans integreras där.
- Varje feature har `task/<epic-id>-<task-id>` från aktuell epic-branch, exempelvis `task/e01-f01`, i separat worktree. Implementera i detta task-worktree.
- Worker implementerar, testar och committar egen task. Worker mergear inte, byter inte branch, skriver inte andra worktrees och uppdaterar inte TeamPlayer direkt.
- Integration-rollen granskar, synkroniserar task mot aktuell epic, integrerar Task → Epic och ansvarar för taskstatus.
- Coordinator-rollen slutgranskar epic, öppnar PR och integrerar Epic → main.

Under bootstrap kan den ansvariga utvecklaren utföra rollerna sekventiellt. Ange rollövergång vid review och merge; Worker-uppdragets gränser består under implementation. När respektive orchestratorservice finns utförs kritiska operationer genom den. En framtida service behandlas inte som redan tillgänglig.

Utvecklingens manuella bootstrap-worktrees saknar produktens registrerade run-/runtime-livscykel. Adoptera dem inte och fabricera inte ownership-, session-, slot- eller statebevis för att få en service att acceptera dem. Under denna bootstrap utför ansvarig roll Git-operationen genom GitAdapter efter separata branch/path/bas-/SHA-kontroller, sparad faktisk review och verifiering; dokumentera undantaget i leveransunderlaget. Produktservices används för registrerade produkt-/testruns. Undantaget gäller utvecklingsbootstrapen och ger ingen Worker mergebehörighet eller rätt att kringgå produktens policy.

Bevara befintliga lokala ändringar. Kontrollera branch, worktree, arbetsläge och bascommit före arbete. Kodberoenden till annan epic hämtas normalt efter dess main-merge. Synkronisering epic → task är en särskild integrationsoperation; leveransmerge går Task → Epic → main med `--no-ff`.

## Implementation och verifiering

Leverera taskens hela avgränsade resultat med relevanta fel-, omstarts- och återförsöksfall. Bygg endast den struktur som behövs. Vid scopeändring: uppdatera först backlogg och styrande kontrakt, därefter TeamPlayers beskrivning och acceptans med färsk version. Fortsätt när båda beskriver samma uppdrag.

Kör meningsfulla kontroller för de berörda kraven. Prioritera tillstånd, persistens, idempotens, rollkontroll, worktree-isolering, samtidighet och aktuella reviewcommits. Använd temporära Git-repositories, SQLite-filer och avgränsade testepics. Redovisa verkliga integrationer separat från simulerade adaptrar. För dokumentändringar räcker relevanta länk-, innehålls- och konsistenskontroller.

F-01 fastställer start-, test- och buildkommandon i README. Använd dessa och versionslåset uv.lock; kör inga påhittade projektkommandon. Markera bara acceptans som faktiskt verifierats.

## Status och hinder

Epics använder endast `Planned`, `Active`, `Done`:

- `Planned`: epicens arbete har inte startat; väntan på beroenden ändrar inte detta.
- `Active`: Coordinator har startat epicen. Statusen består under implementation, review, korrigering, paus, blockerare och väntan på PR/main-integration eller slutverifiering, även när alla tasks är Done.
- `Done`: alla tasks är Done, samlad acceptans och slutreview är godkända, epicen är mergad till main och slutverifieringen passerar.

Sätt epicen Active vid start och senast när dess första task plockas. Stäm av epicstatus efter varje task och vid review/integration. En påbörjad epic återgår inte till Planned vid hinder. Dokumentera hindret och nästa åtgärd separat; epicen får inte Attention. Vid fortsatt arbete i en tidigare Done-epic krävs dokumenterat återöppningsbeslut, Active och ny verifierad leverans innan Done igen. En ren dokumentuppdatering startar ingen ny implementationsepic.

Tasks använder de etablerade lokala Kanban-värdena `Planned`, `Active`, `Attention`, `Done`. De motsvarar planerad, pågår, behöver åtgärd och klar. Tabellen nedan gäller tasks.

| TeamPlayer API-status | Lokal Kanban | Användning |
| --- | --- | --- |
| Pending | Planned | Ej startad task. |
| InProgress, Testing, Paused | Active | Arbete, verifiering eller tillfällig paus; Paused är inte en blockerarrapport. |
| Blocked, NeedsInput, NeedsApproval, NeedsBudgetApproval, Failed | Attention | Dokumenterat hinder, beslut, budgetbehov eller misslyckad körning. |
| NeedsReview | Attention | Väntan på faktiskt granskningsbeslut utifrån. |
| Done | Done | Granskad, integrerad och verifierad task. |

Vanlig review/fix-loop ligger kvar i `InProgress` eller `Testing`. `Cancelled` kan synas i TeamPlayers Done-kolumn men uppfyller inte taskens acceptans eller definition av Done; redovisa avgränsning uttryckligen.

Vid hinder: ange orsak, vad som provats, behövd input/åtgärd, berörda resurser och nästa ansvariga roll. Skriv detta i backloggen och TeamPlayers taskbeskrivning/statusReason med aktuell version. Vid avbrutet nätanrop: återläs för att avgöra om skrivningen genomfördes innan samma ändring upprepas. Ett hinder kring TeamPlayer får inte leda till en falsk lokal framgångsstatus.

## Task Done och epicintegration

Worker lämnar `READY_FOR_REVIEW` med task-ID, branch, commit, tester och begränsningar. Integration-rollen kontrollerar senaste epicbas, genomför review, integrerar godkänd task och kör relevanta integrationstester. Först därefter får tasken sättas till `Done` med färsk TeamPlayer-version.

Uppdatera taskens kriterier, featurestatus, Kanbanrad och verifieringsunderlag i den aktuella backloggen (Backlog-V2.md för V2). Registrera testkommando/resultat, granskad task/epic-SHA och merge-SHA. Epicens antal verifierade kriterier räknas från dess egen acceptans, inte antalet avslutade tasks. Stäm av status innan nästa task väljs.

När alla tasks är Done: kör samlad build/test/epicacceptans, öppna PR mot main, granska diff, kontrakt, schema/migrationer, rollkontroll, recovery och dokumentation. Verifiera mot aktuell main och gör om berörda kontroller vid ändrad bas eller konflikter. Coordinator integrerar efter godkänd slutreview. Epicen blir Done efter main-merge och slutverifiering, med PR-referens och mergecommit i backloggen.

Coordinator skriver då Done via `update_epic_status` med färsk epicversion och återläser `list_epics`. Uppdatera Kanbanrad med samma status och underlag. Synka även epicbeskrivningen via `update_epic_details(projectId, epicId, version, description)` med färsk version från `list_epics` och återläs resultatet. Om redigeringen misslyckas dokumenteras textavvikelsen och nästa ansvariga roll separat från statusfältets synk. Vid versionskonflikt eller okänt nätutfall: återläs innan nytt försök. Om TeamPlayer-synk återstår, registrera väntande synk och faktisk Git-verifiering; upprepa inte merge och rapportera inte att statuskällorna är synkroniserade.

Om Git-merge lyckas men verifiering eller TeamPlayer-synk misslyckas: behåll faktisk merge-SHA, dokumentera kvarvarande steg och sätt inte Done i förtid. Återförsök endast steget som saknas.

## Granskningsregler

- Flagga Done utan review, faktisk merge och verifiering.
- Flagga start som kringgår tilldelning, beroende, unik taskägare eller slotreservation.
- Flagga godkännande som avser äldre task-, epic- eller maincommit.
- Flagga kritiska operationer som litar på agentens rollargument eller rapport i stället för verifierade fakta.
- Flagga hemligheter i kod/loggar/prompts samt cleanup av osäkrat eller aktivt arbete.

Rapportera ändrade filer, verifiering, TeamPlayer- och backloggstatus samt konkret kvarvarande åtgärd. Dessa instruktioner ger ingen automatisk delegering till parallella implementationsagenter.
