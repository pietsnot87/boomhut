# Opdracht: Boomhut op server-bob zetten

Stand: 2026-12-11. Voor Claude Code op server-bob (192.168.2.8). Henk start met:
"voer docs/opdrachten/op-bob-zetten.md uit van github.com/pietsnot87/boomhut" (de repo staat nog niet op bob).

## Wat het is
Boomhut is een nieuwe Flask-app op Henk Basis (net als heerd, slang en scrobble-road op bob). Hij draait voorlopig
**alleen thuis**: http://192.168.2.8:8087, zonder subdomein en zonder https. Eerst alleen voor Henk (ouder) en Gijs
(kind).

## Regels
- Werk alleen in `~/docker/boomhut`. Raak geen andere apps, containers of poorten aan.
- `sudo` en alles waar Henk iets voor moet doen: stop en vraag het hem, met het exacte commando.
- Geheimen (token, SECRET_KEY) nooit in git, nooit in de chat herhalen; alleen in `.env` of de git-instellingen.
- Iets onverwachts (poort bezet, map bestaat al, fout bij bouwen): niet omheen werken, stop en meld het.

## Stappen

1. **Controleren vooraf**
   - `ss -ltn | grep ':8087 '` moet leeg zijn. Is 8087 bezet: stop en meld welk proces.
   - `~/docker/boomhut` mag nog niet bestaan.
   - Kijk hoe de andere apps op bob hun repo ophalen (`git -C ~/docker/heerd remote -v`, `git -C ~/docker/heerd config
     --get-regexp credential`). Boomhut gaat op dezelfde manier (besluit 17: per repo een eigen fine-grained token).

2. **Token** (alleen Henk kan dit). Vraag Henk:
   > Maak op GitHub een token voor alleen boomhut: github.com/settings/personal-access-tokens/new → naam
   > "bob boomhut" → Repository access: **Only select repositories** → `boomhut` → Permissions → Contents:
   > **Read-only** → Generate. Plak hem hier (of zet hem zelf neer zoals bij heerd).

   Zet de token op dezelfde manier als bij heerd. Lees hem daarna niet terug in de chat.

3. **Klonen**: `git clone https://github.com/pietsnot87/boomhut.git ~/docker/boomhut` (met de token zoals bij heerd).

4. **Instellen**
   ```
   cd ~/docker/boomhut
   mkdir -p data
   cp env.voorbeeld .env
   ```
   In `.env`: `SECRET_KEY` vullen met de uitvoer van `python3 -c "import secrets; print(secrets.token_hex(32))"`.
   Laat de rest staan: `POORT=8087`, `BASIS_URL=http://192.168.2.8:8087`, `COOKIE_SECURE=0`, `TOEVOEGEN=0`.
   Controleer met `docker compose config` dat het klopt (poort 8087, volume `./data`, `./app` alleen-lezen).

5. **Starten**: `docker compose up -d --build`. Wacht tot `docker compose ps` *healthy* zegt (max. 2 minuten) en
   controleer `curl -s http://127.0.0.1:8087/gezond`. Lukt het niet: `docker compose logs --tail 50` en meld het.

6. **Accounts**
   ```
   docker compose exec app python -m app.beheer beheerder-maken "Henk" henk
   docker compose exec app python -m app.beheer account-maken "Gijs" gijs kind
   docker compose exec app python -m app.beheer accounts
   ```
   Geef Henk beide links (7 dagen geldig, één keer te gebruiken), met deze uitleg:
   - **Henk**: open je link op je eigen laptop of telefoon (thuis, op wifi) en kies een wachtwoord. Je bent dan Ouder.
   - **Gijs**: open zijn link op **Gijs' laptop**, kies een wachtwoord en log in. Gijs blijft daarna ingelogd, hij
     hoeft het wachtwoord niet te kennen. Bewaar het wachtwoord in Bitwarden.
   - Daarna kan ieder via Mijn blaadje een gebruikersnaam en een kleur kiezen.
   - Een nieuwe link voor later: `docker compose exec app python -m app.beheer link gijs`.

7. **Backup**: de nachtelijke rsync van `~/docker` naar de NAS neemt de map vanzelf mee. Controleer in het
   backupscript dat het `~/docker` in zijn geheel kopieert (geen lijst met losse apps). Staat er een lijst: meld het
   aan Henk, niet zelf aanpassen. De app maakt daarnaast zelf elke dag een kopie in `data/backups/`.

8. **Afronden**: vertel Henk in drie regels wat er draait, de twee links, en of de backup-check goed was. Kun je
   pushen naar de repo: zet onder 2026-12-11 in `docs/log.md` een regel "Op bob gezet" en zet in `docs/todo.md` het
   punt "Op bob zetten" op afgehandeld (weghalen). Kun je niet pushen (token alleen-lezen): laat het, Claude in de
   chat werkt de docs bij.
