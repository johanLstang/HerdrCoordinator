# Processlås och återtagning på samma värd

Alla controllerprocesser för ett projekt använder samma SQLite-fil och samma Git-repository på ett lokalt filsystem med flock-stöd. Låsfilerna ligger kvar efter avslutad operation. Filens ålder och innehåll anger inget om ägaren. Låt filerna ligga kvar även efter en processkrasch.

| Ordning | Resurs | Vad låset skyddar |
| --- | --- | --- |
| 1 | Återställning per databas | Avstämning och återupptagning av journalförda operationer. |
| 2 | Coordinator per projekt | Val av aktiv epic och Coordinator-operationer. SQLite bevarar den aktiva körningens identitet efter att låset släppts. |
| 3 | Scheduler per projekt och repository | En schemaläggare åt gången fattar beslut för projektet. |
| 4 | Task per projekt och lokalt task-ID | Claim, reservation, Git-förberedelse, start och observation av ACK. Parkering och resume tar samma lås. Olika tasks kan arbeta parallellt inom projektets slotgräns. |
| 5 | Attention per task-run | Den enskilda körningens parkering eller återupptagning. |
| 6 | Integration per Git common-dir | Alla worktrees delar samma skydd vid Task → Epic och Epic → main. Den beslutande tjänsten verifierar roll, ägarskap och aktuella commits under låset. Ett pågående skrivande Git-kommando behåller låset även om controllern dör. |
| 7 | Integrationsstart per projekt och epic | Den registrerade Integration-agentens journal, uppstart och första instruktion. Coordinator kan redan hålla repositorylåset för den granskade basen när registreringen börjar. |
| 8 | TeamPlayer-synk per databas | Läsning av version och skrivning av tillhörande boardändring. |

En operation tar bara de lås den behöver, i stigande ordning. Omvänd ordning och återinträde ger tjänstens busy-fel direkt. Vid konflikt mellan processer väntar repositorylåset högst fem sekunder. Övriga lås ger busy direkt. En timeout ger ingen rätt att ta över en pågående operation.

Vid varje låstagning skapas en ny intern ägartoken för den anropande processen och exekveringskontexten. SQLite, Git, Herdr och skrivningar till TeamPlayer kontrollerar kontexten före sidoeffekter. En senare låstagning kan återanvända samma filbeskrivarnummer och får då en ny token.

Efter ett avbrott läser nästa controller den beständiga operationen och återupptar den med samma nyckel. Vid Worker-start jämför den bland annat task-run, slot, arbetsyta och startjournal med den namngivna agenten i Herdr. En redan startad Worker kan då kvitteras. Ett okänt utfall lämnar reservationen till avstämning. För en avbruten merge kontrolleras operationsmarkör, föräldrar och branchens läge. [Återställning av avbrutna operationer](../recovery/F-44-operations.md).

Kör processproven på Linux med `uv run --locked pytest -q tests/test_process_ownership.py`. De använder separata controllerprocesser, temporära Git-repositories och SQLite-filer samt en kontrollerad Herdr/Codex-adapter.
