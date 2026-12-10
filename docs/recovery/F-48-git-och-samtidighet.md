# Git när flera processer arbetar i samma repository

Coordinator, Integration och Worker använder sina registrerade anslutningar och runs. Ett operations-ID identifierar ett tidigare försök. Rollen kommer från anslutningen. En låstoken gäller bara för den process och det körsammanhang som fortfarande äger låset.

Vid leverans och synk härleder tjänsten riktningen från operationen och de registrerade arbetsytorna. Den sparar båda granskade commits innan Git startas. Git får källans exakta SHA. En privat `reference-transaction`-hook i den installerade adaptern kontrollerar arbetskatalog, repository, branch och källreferens. När Git förbereder uppdateringen av målreferensen kontrollerar hooken den låsta referensens tidigare SHA och den nya commitens båda föräldrar. Operatörens och repositoryts egna hooks används inte för denna operation.

Före ändringen kontrolleras även lokalt arbete. En ignorerad fil eller katalog som överlappar inkommande sökvägar kan stoppa mergen. En helt ignorerad katalog behandlas som en enhet. Orelaterade byggkataloger kan ligga kvar. Vid en godkänd merge sparas den faktiska commitens SHA. Om en ny commit upptäcks före journalföringen sparas även avvikelsen för avstämning.

## När en manuell Git-ändring behövs

1. Pausa schemaläggningen för den berörda epicen. Kontrollera aktiva operationer och invänta att pågående Git-operationer avslutas innan du skriver i deras worktrees. Vanlig Git och GitKraken tar inte orchestratorns repositorylås. Git låser referenser under sin egen transaktion. Filer i ett worktree kan fortfarande ändras av andra processer.
2. Vid oväntad drift, bevara lokalt innehåll och kontrollera operationens ID, worktree, branch, båda förväntade SHA och aktuella HEAD. Läs Git-status och operationsjournalen. En konflikt kan lämna index och filer i ett mellanläge.
3. Om Git redan har skapat mergen, stäm av markören `herdr-operation:<id>` och commitens två föräldrar. Återuppta samma registrerade operation så att endast återstående steg utförs. En förflyttad branch eller en okänd merge kräver avstämning innan leveransen kan fortsätta.
4. Om de granskade commits har ändrats, säkra operatörens arbete och synkronisera enligt arbetsflödet. Verifiera och granska den nya commitkombinationen. Behåll branch, worktree och journal tills utfallet är klarlagt.

[Processlås och ägarskap](../scheduling/F-46-processlas.md). [Okända resultat och tidsgränser](F-47-tidsgranser.md).
