# MANUAL-01 på Pi

HerdrCoordinator `5aa08a2` körde Coordinator, Integration och två Worker-platser mot en lokal pilotklon av HerdrTests. Board-epic `11943ea1-08d6-45fb-89e9-7bf8ba849328` och dess tre tasks är Done. A räknade Pending, B räknade Done och C kombinerade resultaten efter operatörens svar `007` i samma session. Tom lista gav `007 0 / 0`.

Pilotens lokala main `c2432ca3fe8b47eb456d1eb0a39337273add2432` har föräldrarna `b87fd1b` och `78cf058`. Leveransen stannade lokalt. Underlag i pilotens privata evidence-katalog är operator-notes.md, c-review-ack.json och final-main-verification.json. F-51 kontrollerade Git och körde om båda sviterna på samma commit den 15 december 2026.

```sh
python3 -B -m unittest discover -s tests        # 22 godkända
python3 -B -m unittest discover -s acceptance   # 8 godkända
```

| Observation | Åtgärd i piloten | Uppföljning |
| --- | --- | --- |
| C stoppades när delad Codex ändrades från 0.174.0 till 0.175.0 | Operatören godkände tillfällig återgång. Ursprunglig hash verifierades, 0.175.0 återställdes efter provet. | F-52 isolerar binären. |
| A avslutades före registrering när bwrap saknade .agents | Tomma .agents, .codex och .aws skapades manuellt. Samma run och slot användes igen. | F-53 förbereder monteringspunkterna. |
| B begärde commit före bekräftad start | Operatören kontrollerade kvittens och avsaknad av commit, besvarade hindret och återupptog i samma session. | F-54 hanterar tidig begäran. |
| Två PENDING-rader efter leverans | Läsning av state.db visar epic_schedule och task_schedule i AWAITING_REVIEW utan felorsak. | F-55 skiljer bevakning från oavslutade effekter. |

F-56 säkrar pilotens historik före städning. Publicera aldrig pilotens databas, operatörsfiler eller sessionsloggar som releasebilagor.
