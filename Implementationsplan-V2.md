# Implementationsplan för HerdrCoordinator V2

**Målbild för V2 · 2026-12-15 · [Prioriterad backlogg](Backlog-V2.md)**

Du öppnar en ny eller befintlig Herdr-arbetsyta i projektkatalogen och startar HerdrCoordinator. Du pratar med en Coordinator som känner till projektet, visar läget och fördelar arbetet mellan tre Codex-Workers. När du återkommer hittar du samma projekt, beslut och pågående uppdrag.

**Första användbara leveransen** är ett riktigt uppdrag från samtal till verifierad leverans på Pi:n. En Worker arbetar, två väntar. Därefter aktiveras tre samtidiga uppdrag och automatisk omfördelning. Det gör att vi kan utvärdera användarflödet innan vi felsöker samtidighet.

Planen utgår från [målbilden i Herdr_Workflow](Herdr_Workflow.md), [V1-arkitekturen](Arkitektur%20och%20implementationsplan%20%E2%80%93%20Herdr%20-Codex%20Multi-Agent%20Workflow.md), [V1-driften](docs/recovery/V1.md) och [MANUAL-01](docs/reviews/MANUAL-01.md). Basen är [v1.0.0](https://github.com/johanLstang/HerdrCoordinator/releases/tag/v1.0.0) på `725d716`. Arbetsflödet nedan beskriver produktens mål. V1:s kommandon och begränsningar gäller tills respektive steg är levererat.

| Milstolpe | Leverans | Vad du kan utvärdera |
| --- | --- | --- |
| Tekniskt prov | E-14 · F-60–F-62 | Kan fyra Codex-agenter arbeta i samma Herdr-arbetsyta med säker växling mellan uppdrag? |
| Projektstart | E-15–E-16 · F-63–F-68 | Kan du öppna ett valfritt projekt, starta teamet och återkomma utan manuella skript? |
| Första användarpilot | E-17–E-18 · F-69–F-74 | Kan du få ett befintligt kort levererat och därefter beställa ett nytt arbete i samtalet? |
| Parallell pilot | E-19–E-20 · F-75–F-80 | Kan tre Workers arbeta samtidigt, köa konflikter och ställa frågor genom Coordinatorn? |
| Driftsättning | E-21–E-22 · F-81–F-86 | Klarar installationen omstart, projektbyte, återställning och verifierad leverans på Pi:n? |

## 1. Så ska det fungera

Föreslagen start är `herdr-coordinator start` i den aktuella Herdr-panelen. Kommandot finns ännu inte i V1.

| Situation | Vad du ser och kan göra |
| --- | --- |
| Första start | Guiden visar hittad projektrot, Git-repo och målbranch. Saknas Git får du välja kloning eller lokal initiering. Du väljer TeamPlayer-projekt och bekräftar verifieringskommandon. |
| Nästa start | Coordinatorn visar vad som återupptagits, vad som väntar på beslut och vilka kontroller som återstår. Finns en levande Coordinator visas vägen till dess panel. |
| ”Planera en rapport över Pending och Done” | Du får ett planförslag med befintliga eller nya kort, beroenden, acceptanskriterier, berörda filer och föreslagen fördelning. |
| ”Kör planen” | Coordinatorn sparar beslutet och fördelar godkända uppdrag. Du kan följa varje Worker i en egen panel eller stanna i samtalet. |
| ”Vad pågår?” | Du ser aktuell epic, verifierade resultat, varje Workers läge, väntande beslut och nästa möjliga uppdrag. Frågan ändrar ingen tilldelning eller status. |
| En Worker behöver ett prefix | Coordinatorn visar vilken task frågan gäller. Du svarar `007`. Svaret och mottagarens kvittens kan följas fram till granskningen. |
| Leverans | Coordinatorn redovisar ändringar, tester, kvarvarande begränsningar, PR och verifierad merge till målbranchen. |

**Avgränsning för första V2-releasen.** Samma installation ska kunna användas för flera separata projekt. Varje registrering avser ett Git-repo, ett TeamPlayer-projekt, en målbranch och högst en aktiv epic. Fyra Codex-agenter är normal drift per aktivt projekt. Arbete över flera repon i samma task, dynamisk skalning, automatisk lösning av mergekonflikter och en separat webbpanel skjuts upp.

## 2. Arkitektur och ansvar

| Del | Ansvar i V2 | Utgångspunkt i V1 |
| --- | --- | --- |
| Projektstart | Hitta rot, registrera eller återanslut, välj rätt Herdr-server och arbetsyta. | [CLI](src/orchestrator/cli.py), [konfiguration](src/orchestrator/config.py), [Herdr-adapter](src/orchestrator/adapters/herdr.py) |
| Coordinator, en Codex-session | Föra samtalet, föreslå och fördela arbete, granska resultat, begära integration och redovisa beslut. | [Coordinator](src/orchestrator/application/coordinator_control_service.py), [slutreview](src/orchestrator/application/coordinator_review_service.py) |
| Projektvärd och intern integrationstjänst | Driva händelser även när du inte skriver, kontrollera behörighet, reservationer, Git, tester, review och TeamPlayer-synk. | [Integration](src/orchestrator/application/integration_control_service.py), [schemaläggning](src/orchestrator/application/task_scheduler_service.py), [leverans](src/orchestrator/application/coordinator_delivery_service.py) |
| Worker 1–3, tre Codex-sessioner | Utföra kodning, tester, dokumentation eller analys inom ett tilldelat uppdrag. Rapportera till Coordinatorn via tjänsten. | [Worker-platser](src/orchestrator/application/worker_slots.py), [commit](src/orchestrator/application/worker_commit_service.py), [rapport](src/orchestrator/application/worker_report_service.py) |
| Projektminne | Spara projektidentitet, aktiva körningar, beslut, arbetsfördelning, frågor, kvittenser och verifieringsbevis. | [SQLite](src/orchestrator/persistence/store.py), [audit](src/orchestrator/application/audit.py), [avstämning](src/orchestrator/application/reconciliation_service.py) |

### Beslut som planen bygger på

1. **Fyra agenter totalt.** V1:s separata Integration-agent ersätts i V2 av intern programlogik. Coordinatorn gör den innehållsmässiga granskningen. Projektvärden utför tillåtna operationer med en egen, begränsad tjänsteidentitet. Verktygen binder anrop till registrerad anslutning, projekt, uppdrag och aktuell session. En roll i en prompt ger ingen behörighet.
2. **En stabil Worker-identitet med tillfällig behörighet.** En ledig Worker är startad i en neutral, skrivskyddad arbetsyta. En tilldelning binder Worker, task-run, revisionsnummer, tillåtet filområde, worktree och session. Bara den aktuella tilldelningen kan skriva eller begära commit. En gammal anslutning ska avvisas även om samma Worker får nästa task.
3. **Pröva uppdragsbytet först.** V1:s Codex-start binder arbetskatalog och sandbox till processen. Förstahandsvalet är en beständig session med avgränsade verktyg för filer, testkörning och commit i tilldelat worktree. Prova detta på Pi:n. Om isoleringen kräver processbyte ska projektvärden verifiera stopp, återstart och ny bindning innan arbetet fortsätter. Ett sådant avsteg från beständiga sessioner kräver ett dokumenterat beslut före fortsatt implementation. En öppen fråga måste alltid kunna återgå till sin ursprungliga session.
4. **Planering och körning är separata beslut.** Ett planförslag kan revideras utan att skapa kort. När användaren uttryckligen beställer arbetet får Coordinatorn automatiskt fortsätta inom det godkända omfånget. Inga upprepade godkännanden för varje task. Utökat scope, osäker Git-åtgärd eller otillräcklig behörighet lyfts i samtalet.
5. **Status och bevis har skilda källor.** TeamPlayer styr aktuell status och administrativ tilldelning. Den interna Worker-tilldelningen sparas lokalt. Git visar vad som integrerats. Herdr och Codex visar verklig sessionsidentitet. SQLite håller ihop körning, beslut och väntande operationer. Vid motsägelse stoppas berörd åtgärd tills uppgifterna stämts av.

### Projektkatalog

I det primära Git-arbetsträdet föreslås följande struktur.

```text
AgentCoordinator/
  project.json          projekt-ID, repoidentitet, TeamPlayer-ID, målbranch, version
  verification.json     granskade test- och byggkommandon med arbetskataloger
  state.sqlite3         körningar, beslut, tilldelningar, frågor, kvittenser och händelser
  decisions/            läsbara beslutsloggar som återskapas från journalen
  evidence/             granskningar, testresultat och commitreferenser per körning
  runtime/              lås och lokala anslutningsuppgifter utan hemligheter
```

Använd Git-repots gemensamma metadata för att hitta samma registrering från underkatalog och worktree. Spara lokal projektidentitet och verifiera den tillsammans med repo och board. En fjärr-URL räcker inte för att skilja två kloner. En flytt, kopierad registrering eller ändrad board kräver uttrycklig omkoppling efter avstämning.

Undanta katalogen lokalt via Git-exkludering före första skrivning. Stoppa om sökvägen redan är spårad, en osäker länk eller innehåller okända data. Använd privata katalog- och filrättigheter. Skydda hela katalogen från Workers och testprocesser även om de körs med samma Linux-konto. Håll worktrees, Codex-installation, inloggningsuppgifter och extern backup åtskilda från projektminnet. SQLite är auktoritativ för lokala beslut. Textloggar får återskapas efter avbrott.

## 3. Leveransordning

ID:n fortsätter efter E-13 och F-59. [Backlog-V2.md](Backlog-V2.md) innehåller TeamPlayer-kopplingar, arbetsinstruktioner och kriterier. Varje rad nedan beskriver en epic med tre avgränsade features i implementationsordning. Varje epic bygger på föregående verifierade leverans. **P0** behövs för den första fungerande kedjan eller för säker drift. **P1** fullbordar användarflödet före V2-release.

### E-14 · Verifiera V2:s tekniska förutsättningar · P0

- **F-60** Prova en Coordinator och tre lediga Codex-Workers i en disponibel Herdr-arbetsyta på Pi:n. Testa panelidentifiering, privat runtime, rapport tillbaka utan ny användarprompt och byte mellan två task-worktrees.
- **F-61** Uppdatera TeamPlayer-kontraktet för arkivering. Läs `isArchived` för både epics och tasks. Filtrera före urval och skilj arkiverade beroenden från saknade. Säkerställ att `Cancelled` aldrig uppfyller ett leveransberoende.
- **F-62** Fastställ kontrakt för intern integration, sessioner, meddelanden och återkallad skrivbehörighet. Prova att en Worker nekas egen review, merge, boardändring och åtkomst till tidigare uppdrag.

**Godkänt när** fyra verkliga agenter kan identifieras, ett provuppdrag kan återrapporteras och en gammal Worker-anslutning nekas skrivning efter byte. Arkivprovet ska täcka att `list_tasks` även kan returnera arkiverade kort. Dokumentera minnesåtgång, starttid och vald isoleringsmetod. Om bytet är osäkert stannar leveransen här.

**Kontroll mot V1.** Vid avstämningen efter arkivering returnerade TeamPlayer 13 synliga epics och 155 tasks, varav 96 arkiverade. V1:s [boardmodeller](src/orchestrator/domain/teamplayer.py) saknar arkivfältet. Använd en fryst testbild med samma fördelning och kontrollera att bara 59 produktkort ingår i översikten och att inget av dem är körbart efter avslutad V1. Gör ett separat negativt prov med ett arkiverat Pending-kort. Antalen är testdata och får inte hårdkodas i produkten.

### E-15 · Starta och registrera valfritt projekt · P0

- **F-63** Implementera start från aktuell Herdr-panel, identifiera befintligt repo och hitta primär projektrot från worktree. Utanför Herdr visas en startinstruktion. Återanvänd servern och lämna andra paneler orörda.
- **F-64** Bygg första-start-guiden. Erbjud kloning till tom katalog, nytt lokalt repo eller anslutning till befintligt repo. Hantera katalog med filer, repo utan första commit och saknad målbranch utan överskrivning.
- **F-65** Välj och verifiera konto, TeamPlayer-projekt, Write, målbranch och testkommandon. Skapa `AgentCoordinator/` med versionsmärkt registrering, projektlås och återupptagbara delsteg.

**Godkänt när** samma installation kan registrera två olika projekt utan kodändringar eller pilotskript. En avbruten guide återupptas utan dubbel kloning. Fel konto, läsbehörighet eller fel repo stoppar skrivningar. Inga projektdata syns i Git-diffen.

### E-16 · Starta projektvärd och fyra agenter · P0

- **F-66** Flytta den projektbundna sammansättningen av tjänster från provmiljön till en installerbar projektvärd. Inför en ensam aktiv ägare per projekt, beständig händelsekö och kontrollerat stopp.
- **F-67** Starta Coordinatorn i den valda arbetsytan och tre namngivna lediga Workers. Spara server, arbetsyta, panel, process, Codex-session och profil för varje agent. Visa startfel per Worker.
- **F-68** Skilj Worker-plats från task-run. Inför tre platser i V2-konfiguration, domänmodell, lagring, kapacitetskontroller och återanslutning. Behåll V1:s gränser vid läsning av V1-konfiguration.

**Godkänt när** dubbel start från två paneler ger en Coordinator och tre Workers. Om tredje starten misslyckas återförsöks bara den saknade delen efter fysisk avstämning. Lediga Workers har ingen taskbehörighet och skapar inga TeamPlayer-kort.

### E-17 · Leverera en befintlig task via Coordinatorn · P0

- **F-69** Låt Coordinatorn välja ett befintligt tilldelat testkort, kontrollera beroenden och reservera en Worker. Skapa task-branch och worktree från verifierad epicbas. Kräv korrelerad startkvittens före commit.
- **F-70** Ta emot framsteg, hinder och färdigrapport via registrerade verktyg. Spara händelsen före kvittens. Koppla granskning och korrigering till rätt task, session, kriterium och SHA.
- **F-71** Genomför intern Task → Epic-integration och slutlig PR → målbranch för en prov-epic. Ersätt fasta antaganden om `main` i Git, review, leverans och recovery med verifierad målbranch.

**Godkänt när** ett verkligt uppdrag kan ges och följas helt i Coordinatorns samtal. En Worker levererar medan två väntar. Ändrad bas kräver ny granskning. En dubblerad rapport ger en commitkedja, en integration och samma kvittens. Testa även en målbranch med annat namn än `main`. Fram till E-19 begränsar projektvärden tilldelningen till ett aktivt uppdrag och reserverar hela projektets skrivområde för det uppdraget.

### E-18 · Planera arbete från samtalet · P0

- **F-72** Skilj frågor, planförslag, ändringar och körbeslut åt. Läs projektinstruktioner, backlogg och aktuell board. Presentera resultat, acceptans, beroenden, filområden, verifiering och vad som kräver ett användarbeslut.
- **F-73** Matcha befintliga kort eller skapa godkänd epic och tasks via TeamPlayer-adaptern. Spara planrevision, stabila skapandenycklar och återlästa UUID:n. Kontrollera ägare och versionsnummer före skrivning.
- **F-74** Översätt godkänd plan till körbara uppdrag. Stöd kod, tester, dokumentation och analys. En ren analys lämnar verifierbart underlag utan tom Git-commit. Definiera separat acceptans för leveranser utan kodändring.

**Godkänt när** användaren kan beskriva en liten epic, ändra planen och starta den utan manuell kortregistrering. Ett avbrott efter att TeamPlayer lagrat ett kort ger inga dubbletter. En statusfråga ändrar ingenting. Detta är första användarpiloten.

### E-19 · Fördela tre samtidiga uppdrag utan kollisioner · P0

- **F-75** Modellera läs- och skrivområden för filer, kataloger, API-kontrakt, scheman, byggresurser och testmiljöer. Normalisera sökvägar. Okänt skrivområde kräver precisering eller exklusiv körning.
- **F-76** Reservera task, Worker och alla berörda resurser i samma SQLite-transaktion. Kontrollera aktuellt boardläge före start. Visa konkret köorsak och välj nästa oberoende task enligt prioritet och beroenden.
- **F-77** Kontrollera faktiskt ändrade filer mot reservationen före commit och integration. Kräv ny reservation vid utökning. Återkalla behörighet, bekräfta inaktivitet och tilldela nästa uppdrag automatiskt när granskning och leverans tillåter det.

**Godkänt när** tre oberoende uppdrag kör samtidigt och ett fjärde som skriver i samma fil väntar. Uppdrag fyra ska börja utan ny användarprompt när både fil och Worker är lediga. Två samtidiga schemaläggare får aldrig samma task. Integration till epic sker seriellt.

### E-20 · Samla frågor, beslut och översikt · P1

- **F-78** Visa aktuell epic, verifierade kriterier, Worker per task, framsteg, senaste observation, öppna frågor, kö och nästa åtgärd. Markera inaktuella uppgifter när en källa saknas.
- **F-79** Förmedla en Workers fråga till Coordinatorn med fråge-ID, uppdrag och kontext. Spara svar ordagrant, kontrollera mottagarens kvittens och exponera beviset för granskningen.
- **F-80** Spara beslut och återskapa läsbara loggar. Hantera paus, omplanering och återupptagning. Låt oberoende Workers fortsätta medan en fråga väntar.

**Godkänt när** två samtidiga frågor går att särskilja, `007` når rätt originalsession exakt en gång och kvittensen syns i review. Efter omstart visas samma beslut och återstående arbete. Ett otydligt svar skickas aldrig på chans.

### E-21 · Återställ efter avbrott och uppgradera säkert · P0

- **F-81** Stäm av projektlås, körningar, Worker-identiteter, slots, filreservationer, Git, Herdr och TeamPlayer före ny tilldelning. Vid dubbla eller saknade identiteter krävs riktad återställning.
- **F-82** Prova avbrott före och efter start, kvittens, kortskapande, commit, rapportsvar, merge och statussynk. Återförsök enbart återstående steg. Bevara ocommittade filer och obesvarade frågor.
- **F-83** Verifiera hela uppgraderingskedjan för schema och profiler. Prova uppgradering av en kopia av avslutad V1-state, verifierad backup och återgång med originalversionen. Dokumentera drift, diagnostik, stopp och återstart.

**Godkänt när** återstart från underkatalog, SSH-avbrott, omstart av Herdr och kontrollerad omstart av Pi:n återger rätt projekt och högst tre Workers utan dubbel leverans. En förlorad session ska visas som ett konkret hinder. Gamla V1-körningar får inte automatiskt övertas av V2. Behåll V1:s schema 3 och driftdata i originalskick vid pilotinförandet. Varje tidigare feature som ändrar lagringen ska leverera sin egen versionskontroll och sina migrationstester.

### E-22 · Kör användarprov och leverera V2 · P0

- **F-84** Bygg och installera en versionsmärkt kandidat i separat miljö. Kontrollera att ny och befintlig projektkatalog fungerar utan utvecklingscheckout, manuella databasändringar eller importer från `tests/`.
- **F-85** Kör provmatrisen nedan på Pi:n. Spara sanerade resultat, verkliga commit-ID:n, resursmätningar och operatörens bedömning av samtalsflödet. Åtgärda konstaterade fel och kör om berörda fall.
- **F-86** Kör regression, säkerhetskontroller och återläsning av releasepaket. Genomför slutreview, PR, merge och slutprov. Publicera verifierad V2 med kontrollsummor, uppgraderingsguide och återgångspunkt.

**Godkänt när** samma installerade version klarar samtliga prov i två isolerade projekt, alla obligatoriska kontroller passerar och operatören kan följa guiden från start till verifierad leverans.

## 4. Regler för säker fördelning

**Val av uppdrag.** Läs färska kort för rätt projekt och konto. Filtrera arkiverade kort, tidigare avslut, öppna hinder och ouppfyllda beroenden. Välj inom godkänd plan efter beroenden, prioritet och planordning. Spara skäl för varje överhopp. Kontrollera både TeamPlayers tilldelning och den lokala Worker-reservationen.

**Skrivskydd.** Ett task-worktree isolerar Git-historik. Två worktrees kan ändå ändra samma fil eller använda samma databas. Reservationer jämförs därför på projektnivå. Läsning kan delas när ingen samtidigt ändrar resursen. En katalogreservation gäller även underkataloger. Länkar, namnbyten, borttagningar och genererade filer ska omfattas. En nekad utökning lämnar arbetet intakt. Otillåtna ändringar får aldrig levereras.

**Färdigrapport.** Varje rapport innehåller projekt, task-run, tilldelningsrevision, session, rapport-ID, resultat, ändrade filer, eventuell commit, tester och begränsningar. Projektvärden sparar mottagandet och meddelar Coordinatorn. En upprepad rapport med samma innehåll får samma kvittens. Samma ID med annat innehåll stoppas för avstämning. Först efter kontroll mot aktuella Git-data får granskning och integration fortsätta.

**Väntan och nästa task.** En Worker som väntar på input behåller uppdraget och sin sessionskoppling. Skrivning spärras vid parkering. I första V2-versionen hålls den logiska Worker-platsen för den väntande sessionen. De övriga kan fortsätta. Om alla tre väntar visar Coordinatorn de beslut som krävs. Ingen fjärde Worker startas.

**Status.** Behåll epicstatusarna Planned, Active och Done samt taskkolumnerna Planned, Active, Attention och Done. En Worker-rapport kan utlösa review. En ändring blir Done efter verifierad integration. För rent analysarbete sparas granskat resultat och kriteriebevis som underlag för epicens slutreview. Om hela uppdraget gäller analys kan resultatet levereras som en granskad rapport i repot. En epic är Active till verifierad merge på målbranchen och bekräftad TeamPlayer-synk. Vid lyckad merge och nätfel sparas SHA och väntande synk. Ingen ny merge får ske.

## 5. Prov på Pi:n

Enligt operatörens beslut 2026-12-16 används TeamPlayer-projektet HerdrCoordinator. Använd en separat klon av HerdrTests och ett andra tillfälligt projekt med varsin ny prov-epic och skilda task-ID:n. Kontrollera lokalt projekt, tillåtna kort och ägare före varje skrivning. Använd nya ID:n. Bevara V1-piloten och de arkiverade korten. Skilj adaptertester från prov med verkliga Herdr-paneler, Codex-sessioner och TeamPlayer-ändringar.

| Prov | Genomförande | Bevis som krävs |
| --- | --- | --- |
| A · Första start | Börja i ett tomt projekt och därefter i ett befintligt repo med lokala filer. Avbryt guiden en gång. | Inga förlorade filer. Samma registrering återupptas. Bara saknade uppgifter efterfrågas. |
| B · Återanslutning | Starta igen från underkatalog och registrerat worktree under arbete. | Ett projektlås, en Coordinator, tre Workers och samma öppna frågor. Inga dubbla kort eller processer. |
| C · Planering | Be om en plan, ändra ett kriterium, fråga om status och godkänn sedan genomförandet. | Planrevision och kort-ID:n matchar. Bara det godkända uppdraget startar. |
| D · Samtidighet | A skriver `pending.py`, B skriver `done.py`, C skriver `guide.md`. D vill också skriva `pending.py`. | Tidslinjen visar överlapp för A–C. D väntar med synligt skäl, får aktuell bas och startar automatiskt efter frigivning. |
| E · Input | Låt C fråga efter rapportprefix. Svara `007` endast i Coordinatorns samtal. | Båda nollorna bevaras i rätt session, kvittens, granskning och verifierat resultat. A och B kan fortsätta. |
| F · Review och avbrott | Ändra epicbasen efter review, upprepa färdigrapport och bryt anslutningen efter merge före boardsynk. | Gammal review avvisas. Ny verifiering, en merge, en Done och korrekt återupptagen synk. |
| G · Isolering | Byt projekt och återanvänd en tidigare Worker-anslutning efter uppdragsbyte. Prova åtkomst till projektminnet. | Fel anslutning nekas. Inga filer, samtal, bokningar eller kort blandas mellan projekt. |
| H · Drift | Återställ från verifierad backup, starta om och kontrollera slutläget. | Rätt commit, taskägare, sessioner, beslut, lediga resurser och verifierad återgång till V1 från separat kopia. |

## 6. Från plan till genomförande

1. **Första kandidat är [F-60](Backlog-V2.md#f-60).** Stäm av aktuellt kort, provmiljö och beroenden enligt [utvecklingsprocessen](Utvecklingsprocess.md). Vid scopeändring uppdateras backlogg och berörda kontrakt före TeamPlayer.
2. **Utvärdera efter E-14, E-18 och E-20.** Besluta först om sessionsisoleringen, prova sedan ett riktigt användaruppdrag och sist det fulla flödet med tre arbetande Workers. Använd resultatet för att justera följande steg innan de plockas.
3. **Följ projektets utvecklingsprocess.** [Utvecklingsprocess.md](Utvecklingsprocess.md) och [AGENTS.md](AGENTS.md) gäller fortsatt för bygget av HerdrCoordinator. Implementera en feature i taget i eget task-worktree. Behåll granskning, Task → Epic → main och separat verifiering av varje epic. De tre samtidiga Workers som ingår i V2 provas i avgränsade produktkörningar.

Aktuell arbetsstatus finns i TeamPlayer och speglas i [V2:s Kanbanöversikt](Backlog-V2.md#kanbanöversikt).
