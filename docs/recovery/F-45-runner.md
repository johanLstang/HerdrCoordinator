# F45 native runner och kontrollpunkter

Detta underlag startar inga agenter. F45.A1–A3 kräver faktiska avbrottsresultat.
Runnern återanvänder F41:s native-komposition för ursprungliga registrerade
Coordinator/Integration/Worker-services. F45 har egna server-, board-, run- och
lagringsidentiteter. Tidigare provs verktygsgodkännanden överförs inte.

## Fryst start

`tests/native_f45_setup.py <state-dir>` finaliserar endast en ännu oregistrerad
fixtur. Den kräver ren task/e11-f45, oförändrad seed och tom produktinventering.
Den skriver exklusivt config.json, preflight.json och runtime-source; tidigare
förberedelser eller konfigurationer skrivs inte över. Den ursprungliga
settings.json/manifest.json bevaras som förberedelseunderlag. De slutliga
runtime-inställningarna finns i config.json och använder isolerade bwrap-tester.

MCP- och operatörsprocesserna laddar produkten från runtime-source/src.
Källpins kontrolleras innan native-/boardanslutningar öppnas. Ändra inte dessa
filer eller profiler efter registrering; recovery använder samma konfiguration.
Inga secrets skrivs i konfigurationen; TeamPlayer hämtas via befintlig skyddad
operatörsautentisering, som inte exponeras i Worker-profilerna.

## Native-grind

Starta endast den egna namngivna servern `hc-f45-r1` när HERDR_ENV=1.
Använd aldrig defaultservern för avbrottsprovet. Serverversion kontrolleras före
start. Kör därefter den frysta native_f45_probe.py med config-sökväg och kommando:

1. `preflight.json start-preflight`: ursprunglig TaskStartService skapar separat
   ofarligt Worker-prov. Upprepad observation använder samma task/startnyckel.
2. Kontrollera faktisk startup/ACK och eget worker_commit i native-sessionen.
   Vid en faktisk approval-dialog: läs agent get/read och inhämta användarbeslut
   innan UI besvaras, enligt installerad `herdr --skill`.
3. `preflight.json stop-preflight`: bekräfta fysisk STOPPED via originalservice.
4. `config.json start-coordinator`: registrera original-Coordinator och dess ACK.
5. `config.json refresh-gate`: mät OS-gränser igen och verifiera faktisk native
   brokercommit, session, MCP-konfiguration, Git, process-stopp och Coordinator-ACK.
6. `config.json send-coordinator <promptfil>`: sparar intent med text-hash och
   tidigare turn-ID:n före prompt. RETURNED/UNKNOWN återanvänds aldrig som skäl
   för blind omsändning. Native Coordinator och Integration fattar uppdragsbeslut.

Enbart sandboxmätning, ett positivt JSON-dokument eller ett användargodkännande
kan inte öppna native-grinden. Saknad verifiering lämnar claim i WAIT.

## Före/efter och omstart

`config.json checkpoint <unik-etikett>` skapar privat exklusiv kontrollpunkt med
konsekvent SQLite-backup, alla journaler, Git-refs/bundle/föräldrar, arkiv med
även ocommittade arbetsfiler, boot-ID, observerade processidentiteter, namngiven
Herdr-status och read-only audit/boardversioner. Kommandot kör inte recovery.poll,
resume, scheduling, merge eller någon avbrottsåtgärd. Observationerna har egna
tidsstämplar; en distribuerad atomisk ögonblicksbild påstås inte.

Offlineinsamling efter tappad anslutning körs med frysta
`native_f45_checkpoint.py <config.json> <unik-etikett>`. Den läser SQLite i ro-läge
och kan aldrig skapa en saknad databas. TeamPlayer/audit samlas separat när de
ursprungliga anslutningarna åter är åtkomliga. Saknad resurs/osäkert utfall behålls
som sådant, inte som en inaktivitets- eller Done-attestering.

Arkiven är privat underlag: publicera inte native-trådar, operatörsinput eller
hela databaser i Git. En ändrad boot-identitet bevisar värdomstart men inte korrekt
recovery; originalruns, slots, sessions-ID, arbete, reviews, operationsnycklar,
merge-SHA och synkutfall måste fortfarande jämföras. Pi-omstart utförs sist av
operatören efter att aktiva provruns kontrollpunkt och efterinsamling är klara.
