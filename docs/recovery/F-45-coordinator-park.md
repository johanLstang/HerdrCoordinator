# F45: icke avslutande parkering av Coordinator inför tjänst/värdomstart

Kontrakt före kod: befintlig CoordinatorRuntimeService.stop är avsiktligt
terminal (STOPPED/completed_at); den ska inte ändras till implicit återöppning.
F45:s planerade Herdr-/Pi-omstart behöver kunna säkra en fortfarande ACTIVE
original-Coordinator och senare återuppta samma Codex-session. Någon sådan
operatörsväg finns ännu inte. Controller-SIGTERM-fallet är separat verifierat.

En separat betrodd operatörsservice får parkera endast den ursprungliga ACTIVE,
registrerade Coordinatorn utan completed_at. Oförändrad konfiguration, roll,
main/worktree, startregistrering, session och PID/starttider kontrolleras av
originalservicen. Stoppintention och faktisk processgruppsbild sparas före exit.
Ingen körning eller slot avslutas/fabriceras. Befintligt terminalt stopp består.

Återupptagning kräver lyckad originalparkering, verifierad fysisk inaktivitet,
samma maskin, originalsessionens faktiska metadata samt oförändrade verifierade
startfiler/profil. Nyckeln och launch-intent sparas före native resume. Okänt
resultat får bara observeras med samma nyckel; ingen blind omsändning. Ny verklig
process ska ha exakt ursprunglig argv/MCP/profil/cwd/bindning och originalets
resume-SID. Originalstartens processbild och generation samt resumekvittot
uppdateras atomiskt först efter denna verifiering. Business-run/session/branch/
worktree/konfigurationshash består. Inga nya agentverktyg eller rollargument.

En faktisk ny boot är inte bevis för korrekt återhämtning: maskinidentitet,
bevarad SQLite/Git/nativehistorik, originaltilldelning och återläst Herdr-bindning
krävs. Saknad/ändrad pane, session, konfiguration eller oklart launchutfall ger
Attention och bevarad journal. Inga worktrees eller sessioner adopteras.

Verifiering: verklig Git/SQLite med kontrollerade runtimepeers för roll/scope,
terminalt stopp, dubbel park/resume, okänt launchutfall, aktuell generation,
konfigurations-/session-/processdrift och bevarade beslut. Faktisk native
park/resume verifieras separat på R2. R2:s frysta gateway/pins ändras inte;
operatörens nya servicekälla har separat faktisk källpin och originalkontext.

## Kod och kontroller inför nativeprov

51 aktuella Git/SQLite-/lifecycle-/persistensfall PASS, inklusive17 nya
Coordinator-sessionfall. Sex operatorbootstrapfall PASS: fullständig skyddad
källpinmängd, ändrat innehåll/mode/scope och extra/uteblivna filer. Tidigare
separat claim/reviewgrupp61 PASS; dess oförändrade kontrollvägar kompletteras av
aktuella registrerings-/ACK-fall efter den rena ACK-verifieringen extraherats.
Ruff PASS; wheel/sdist byggd med den nya modulen. Slutlig source-SHA registreras
före det faktiska nativeprovet; dessa kontroller är inte nativeacceptans.

Parkering kräver verifierad idle/redo session och inga pågående projektoperationer.
Normala Coordinator-kontrollanrop hålls under pending park/resume. Befintligt
terminalt stop får inte konkurrera. Originalets faktiska startup-ACK kontrolleras
även när processen är parkerad. Main binds före park och kontrolleras åter före
och efter resume-launch; en parallell mainändring lämnar intent pending och
registrerar inte den nya processen. Installerade policyfiler kontrolleras före
resume-intent; ett känt förhandsfel konsumerar ingen launchnyckel.

R2:s nativegateway är fortsatt3ddb298. Den nya operatörskällan fryses separat
med alla Python-/policyfiler och egna bootstrapkontroller. Operatörskompositionen
återanvänder exakt original-R2-konfigurationen och dess faktiska konfigurationshash,
men laddar den separat pinsatta servicen/store-implementationen. Inga gamla filer
hotpatchas eller methods monkeypatchas. Nativeprovet körs i en verifierat stilla
fas; den nya produktens extra pendinggrind verifieras av de kontrollerade fallen.
