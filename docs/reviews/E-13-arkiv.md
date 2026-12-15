# V1-arkiv på Pi

Privat arkiv från 2026-12-15 under `~/.local/state/herdr-coordinator/archives/e13-20261215` med katalogläge 0700. Rådata kan innehålla privata uppgifter. Förvara dem lokalt utanför Git. Arkivet på samma disk skyddar mot städfel. En diskförlust kräver separat säkerhetskopia.

| Fil | Kontroll |
| --- | --- |
| manual-01.bundle | Alla refs, klonad med main `c2432ca3`, 22 enhetstester och 8 acceptansfall godkända |
| HerdrTests.bundle | Alla refs, återläst separat till `9d615f32` och kontrollerad med git fsck |
| manual-01.tar | Pilotens data och evidence jämförda med källan via tar -d |
| F45.tar | F45-provträdet jämfört med källan via tar -d |
| board.json | 52 epics och 155 tasks före märkning, återlästa mot MCP-svaret |

Kontrollera med `sha256sum -c pilots.sha256 board.sha256`. För en fristående återläsning i en ny katalog används `git clone /absolut/sökväg/manual-01.bundle kontroll`. Verifiera commit och kör [pilotproven](MANUAL-01.md). Ingen pilotleverans har pushats.

## TeamPlayer

De 30 historiska prov-epics som låg kvar i Planned eller Active från F23–F45 fick suffixet `[ARKIV]`. MCP-katalogen saknade arkivoperation. Märkningen syns i namnet och döljer inga kort. Återläsning bekräftade ursprungliga beskrivningar och statusar samt oförändrad version och status för de 70 tillhörande tasksen. 39 av dessa hade ingen verifierad Done. Använd produktbackloggens UUID för urval och undvik att starta om proven. Tidigare Done-epics och MANUAL-01 lämnades orörda.
