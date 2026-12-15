# Beslutstidslinje och väntande operationer

För en lokal felsökning anger operatören både projekt-ID och epicens run-ID. Konfigurationen väljer SQLite-databasen. Operatören behöver läsrätt till den. Exempel med en privat lokal exportkatalog:

```bash
umask 077
mkdir -p "$HOME/.local/state/herdr-audit"
uv run --locked herdr-coordinator --config herdr.local.toml \
  --audit-export "$PROJECT_ID" "$EPIC_RUN_ID" \
  > "$HOME/.local/state/herdr-audit/$EPIC_RUN_ID.json"
```

JSON på stdout är en sammanhängande lästransaktion. `decisions` ordnar epicval, tasktilldelning (CLAIMED), statusövergångar, Attention, review och merge efter tid. Varje beslut har en typ, ett resultat och en stabil referens. Taskbeslut har både task-ID och run-ID. Övergångar återger den registrerade aktörens roll och en hash av aktörens identitet. Äldre granskningar och merges som bara anger tjänsten redovisar dess behöriga roll. En Attention-rad skiljer en blockerad Worker från en granskare som behöver input. Behörig Integration läser den konkreta frågan i den registrerade blockeraren.

`pending_operations` listar oavslutade effekter och poster med uttryckligt krav på avstämning. Passiva bevakningar och registrerade reservationer redovisas separat i exportens `registrations`. En historisk bevakning kan finnas kvar även efter Done. Kontrollera slutstatus, commit och frigivna platser innan körningen bedöms som avslutad. För TeamPlayer syns bland annat STATUS_INTENT och HISTORY_INTENT. Stäm av den angivna operationen mot boardens version och sparade kvittens innan en skrivning återupptas. MCP:s runtime_status använder den registrerade anslutningens scope. Worker ser sin task, Integration sin epic och Coordinator det tillåtna projektet i coordinator_overview. Diagnostik på stderr och beslut i SQLite har skilda livscykler.

Besluten läses ur samma beständiga övergångar, reviews och operationsjournaler som styr leveransen. Tidslinjen fungerar också för tidigare databaser med nuvarande schema. Exporten använder utvalda fält och fasta resultatkoder. Råa promptar, input, feedback, nycklar för återförsök och fri feltext ingår inte. Värden för konfigurerade credential-miljövariabler maskeras före utskrift. Exportfilen innehåller fortfarande projektidentiteter och Git-historik och ska förvaras privat.

Behåll SQLite, operationsbevis och säkerhetskopior enligt projektets driftpolicy. För temporära felsökningsexporter på Pi:n används sju dagar. Efter avslutad felsökning kan operatören lista förfallna exporter i den separata katalogen med `find "$HOME/.local/state/herdr-audit" -maxdepth 1 -type f -name '*.json' -mmin +10080 -print` och ta bort just de bekräftade exporterna. Inget automatiskt borttagande av journaler eller sessionsdata sker vid export.
