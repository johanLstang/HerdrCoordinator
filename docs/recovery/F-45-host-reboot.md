# F45: sista manuella Pi-omstartsprovet

Provet är förberett på denna Pi och körs sist. Ingen värdomstart har utförts. [Förberedelsekvitto](F-45-host-preparation.json):
218 skyddade filhashar,6 ursprungliga nativejournaler säkerhetskopierade,
SQLite integrity ok, Gitbundle och6 aktuella arbetsfilsarkiv. Efterinsamlarens
verkliga prov på samma boot gav REBOOT_NOT_OBSERVED/exit3 utan efterarkiv.
Användaren behöver spara annat arbete, köra `sudo reboot`, återansluta till Pi:n
och skriva att återanslutningen är klar i samma Codex-konversation. Starta inte
nya provagenter eller radera sessions-/statefiler. Codex utför efterinsamlingen.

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
