# Opdracht: Boomhut bijwerken op server-bob

Stand: 2026-12-11. Voor Claude Code op server-bob. Henk start met:
"cd ~/docker/boomhut, git pull en voer docs/opdrachten/bijwerken.md uit".

## Stappen

1. `cd ~/docker/boomhut` en `git pull`. Noteer welke commits erbij kwamen (`git log --oneline ORIG_HEAD..HEAD`).
2. Kijk wat er veranderd is: `git diff --stat ORIG_HEAD HEAD`.
   - `Dockerfile`, `requirements.txt` of `docker-compose.yml` veranderd: `docker compose up -d --build`.
   - `env.voorbeeld` veranderd: vergelijk met `.env` en meld Henk welke regels er nieuw zijn (niet zelf invullen,
     behalve als het commitbericht of de opdracht zegt wat erin moet). Daarna `docker compose up -d --force-recreate`.
   - Anders: `docker compose restart` is genoeg (de code is een alleen-lezen volume).
3. Wacht tot `docker compose ps` *healthy* zegt en controleer `curl -s http://127.0.0.1:8087/gezond`.
   Lukt het niet: `docker compose logs --tail 50` en meld het aan Henk; niet zelf code aanpassen.
4. Staat er in `docs/opdrachten/` een nieuwe opdracht die bij deze versie hoort (zie `docs/todo.md`, onder Nu): noem
   hem en vraag of Henk hem nu wil laten uitvoeren.
5. Vertel Henk in twee regels welke versie er nu draait (`curl -s http://127.0.0.1:8087/gezond`) en wat er nieuw is
   (bovenste bericht in `app/nieuws.md`).
