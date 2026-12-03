# F45: verifierad stoppväg vid utbytt installerad Codex

Nativefynd: installerad Codex är nu0.173.0/SHA873b852, medan original R3
registrerade0.172.0/SHA28c24ad. De två fortfarande levande originalprocessernas
`/proc/<pid>/exe` har faktiskt originalhash28c24ad; inoden är borttagen från
installationskatalogen efter paketbytet. Privat kernel-/Herdr-underlag bevarat.
Första stoppförsöket avvisades före intent/sidoeffekt med
EXECUTION_POLICY_FILES_UNVERIFIED. Ingen pin eller global installation ändrad.

## Kontrakt före rättning

- Start, resume, vanliga runtimekontroller och agentverktyg kräver fortsatt
  verifierade installerade policyfiler. Ny installerad hash får inte ersätta
  originalets pin. Vanlig driftkontroll ska fortfarande ge Attention.
- En separat intern stoppverifierare får endast användas av befintliga
  operatörsstopp för registrerad Worker/Integration/Coordinator. Inget nytt
  agentargument eller MCP-verktyg införs.
- Kontrollera originalets fullständiga argv/MCP/profil, cwd, pane/terminal,
  sessions-ID och registrerade PID/starttider. Läs dessutom verklig körande
  ELF via `/proc/<pid>/exe` och kräv originalets SHA256. Enbart gammal filsökväg,
  agentrapport eller ny installerad binär räcker inte.
- Färsk kontroll krävs före stopintent och vid fortsatt stopp. Ordinarie
  processgruppsbevis och verifierad fysisk inaktivitet krävs före slotrelease.
  Befintlig stop/retry-journal och skydd mot ändrad generation behålls.
- Stoppverifieraren ger ingen rätt att starta om, resumea, claima, committa,
  granska, mergea eller sätta Done. Frysta R3-gatewayfiler/argv förblir orörda;
  den separata operatörskompositionens uppdaterade källor pinsätts.

Verifiering kräver verklig lokal ELF-process som överlever att dess diskfil
ersätts: normal verifiering nekar, korrekt stoppmål accepteras, fel image/hash,
PID/starttid, argv, session eller scope nekar. Kontrollera även att ordinarie
start/resume förblir nekad och att stopp/retry inte ger dubbla exits eller
osäker slotrelease. Kontrollerade lokala processer är inte nativeacceptans.
Faktiskt stopp av originalprovet redovisas separat före nästa oberoende försök.

## Verifierad kod inför native stopp

86 PASS: verklig lokal ELF-utbytesregression, runtime-livscykel, Coordinator,
Codexprofiler, starter och separata recoveryprofiler. Två explicit opt-in
nativegränstester hoppades över; de räknas inte som verifierade.11 PASS:
oberoende försöksförberedelse och checkpoints med verklig Git/SQLite, bevarade
originalfiler/refs, återanvänd preflightrepo, oförändrad seed och nekad kollision.
Grupperna är disjunkta (97 unika PASS); tidigare överlapp summeras inte.
Ruff och wheel/sdist-build PASS för produktkoden. Inget faktiskt native-stopp
eller nytt nativegrindresultat påstås ännu.

Originalets verkliga ELF har arkiverats privat, SHA28c24ad verifierad, utan att
ändra global installation, symlänk, R3-konfiguration eller gateway.
`native_f45_attempt.py` förbereder separat state/spec från oförändrad mainseed
och två godkända repositoryrötter. `finalize(..., preflight_config=...)` återanvänder
endast förberedelsens bundna preflightrepo/maincommit och ger egen preflight-
identitet. Det kopierar inga godkända nativegrindar eller verktygsbeslut.
