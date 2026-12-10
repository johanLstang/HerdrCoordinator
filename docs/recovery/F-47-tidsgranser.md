# Tidsgränser, återförsök och okända resultat

| Operation | Budget | När tiden går ut |
| --- | --- | --- |
| Herdr-start | 30 s på servern, 35 s för CLI-anropet | Läs startjournalen och kontrollera den namngivna agenten i rätt pane och worktree. Behåll run och slot. |
| Instruktion och ACK | Worker har 1–45 s enligt startens konfiguration. Förberedelse och skickad instruktion har separata tidsgränser i journalen. | Läs den ursprungliga sessionens ACK och dess tidpunkt. Upprepad observation förlänger inte den sparade tidsgränsen. |
| Review | Den valfria reviewfunktionen har schedulerns tidsgräns, normalt 45 s. Codex-metadataläsaren har 15 s per protokollsvar. | Integration återfår kontrollen. Ett sent svar får inte godkänna den aktuella koden. Kontexten kan granskas via de vanliga reviewverktygen. |
| Git | 30 s per kommando. Före integration väntar repositorylåset högst 5 s. | Vid möjlig merge återläs samma operationsnyckel. Kontrollera branch, worktree, operationsmarkör, källcommit och båda föräldrarna före fortsatt leverans. |
| Verifiering | Standard 300 s. Konfigurerade Worker-tester och epicsteg har högst 3 600 s per steg. | Spara testoperationens resultat och kontrollera eventuella filändringar. En ny verifiering använder en ny nyckel efter avstämning. |
| TeamPlayer | Normalt 20 s per MCP-anrop. En spegling har en gemensam gräns på 120 s för nätverksdelen. | Journalen bevarar avsikt, extern version och redan bekräftade steg. Läs målobjektet innan en oavslutad skrivning återupptas. |

TeamPlayers läsanrop och katalogsidor får högst tre försök per begäran. Vid transportavbrott, timeout eller tillfälliga HTTP-fel väntar adaptern 0,25 s respektive 0,75 s före nästa försök. Ett uttryckligt behörighetsfel, felaktigt svar eller felaktigt schema avslutar anropet direkt. En skrivning får ett transportförsök. Vid borttappat svar används befintlig versionskontroll och journal för att avgöra om ändringen redan genomfördes.

När läsbudgeten tar slut innehåller diagnosen `TEAMPLAYER_READ_BUDGET_EXHAUSTED`, kategori, operation, tillhörande run, anropat verktyg, antal försök och nästa åtgärd. Speglingens journal behåller diagnosen tills läget har stämts av. Återställ anslutningen och kör samma spegling igen. En trasig boardsynk påverkar inte en genomförd Git-merge eller en Workers slot.

Vid review skrivs kontext-ID i journalen före anropet. Efter avbruten kontakt väntar Integration på beslut för just den kontexten. Kontrollera granskarens resultat och lämna beslut genom ordinarie reviewverktyg mot aktuella commits. En synkron operatörsfunktion som fortsätter efter timeout kan uppta en bakgrundstråd fram till retur. Under tiden väntar nya synkrona reviewanrop till samma scheduler. Kooperativa async-funktioner avbryts vid deadline. Mänsklig granskning kan fortsätta utanför transportens tidsbudget.

På Linux startar orchestratorn lokala test- och adapterkommandon i egna processgrupper. Vid timeout avbryts den lokala gruppen. Efter avslutat test rensas även gruppens återstående hjälpprocesser innan resultatet används. Testhjälpare måste stanna i testets processgrupp för att omfattas av städningen. Herdr-servern och redan registrerade agenters livscykel hanteras separat. [Återställning av avbrutna operationer](F-44-operations.md).

Kör de riktade process- och transportproven med `uv run --locked pytest -q tests/test_deadlines.py`.
