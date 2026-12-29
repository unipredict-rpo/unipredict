# UniPredict

Študentska igra, v kateri z DA ali NE napovedujemo izide dogodkov, zastavljamo navidezne točke (TUM) in tekmujemo na lestvicah študentov in fakultet. Skupinski projekt pri predmetu Razvoj programske opreme, UM FERI.

**Tehnologije:** Python, Flask, PostgreSQL, Docker Compose, Bootstrap, pytest

## Zagon

Potrebuješ [Git](https://git-scm.com) in [Docker Desktop](https://www.docker.com/products/docker-desktop/). Docker Desktop mora biti zagnan.

1. Prenesi projekt:

   ```bash
   git clone https://github.com/unipredict-rpo/unipredict.git
   cd unipredict
   ```

2. Kopiraj nastavitve in v datoteki `.env` zamenjaj vse tri vrednosti `zamenjaj`. V geslih uporabi samo črke in številke. `ADMIN_PASSWORD` naj ima vsaj 15 znakov.

   ```bash
   cp .env.example .env
   ```

3. Zaženi aplikacijo:

   ```bash
   docker compose up --build -d
   ```

4. Ustvari tabele in dodaj začetne podatke (fakultete, kategorije in administratorja):

   ```bash
   docker compose exec web flask --app app db upgrade
   docker compose exec web flask --app app seed
   ```

5. Odpri <http://localhost:8000>. Povezavo z bazo preveriš na <http://localhost:8000/api/health>, kjer mora pisati `"database": "ok"`.

Aplikacijo ustaviš z `docker compose down`, podatki ostanejo.

## Pogosti ukazi

| Ukaz | Kaj naredi |
| --- | --- |
| `docker compose up -d` | zažene aplikacijo v ozadju |
| `docker compose logs -f web` | prikaže izpis aplikacije |
| `docker compose exec web python -m pytest` | požene teste, aplikacija mora teči |
| `docker compose exec web flask --app app db upgrade` | posodobi tabele, zaženi po vsaki novi migraciji |
| `docker compose down` | ustavi aplikacijo, podatki ostanejo |
| `docker compose down -v` | ustavi aplikacijo in **izbriše vse podatke v bazi** |

Spremembe kode so vidne takoj. Po spremembi `requirements.txt` ali `Dockerfile` znova zaženi `docker compose up --build`.

## Pogoste težave

| Težava | Rešitev |
| --- | --- |
| `Cannot connect to the Docker daemon` | zaženi Docker Desktop |
| `port is already allocated` | vrata 8000 uporablja drug program, zato ga zapri |
| `relation ... does not exist` | tabel še ni, zaženi ukaza iz 4. koraka zagona |
| `ADMIN_PASSWORD` ni nastavljen | dodaj ga v `.env` in znova zaženi `docker compose up -d` |
| baza zavrne geslo po spremembi `.env` | zaženi `docker compose down -v` in ponovi 3. in 4. korak zagona, podatki se izbrišejo |

## Zgradba

| Mapa | Vsebina |
| --- | --- |
| `app/templates`, `app/static` | strani, videz in JavaScript |
| `app/api` | REST API |
| `app/services` | pravila igre, uporabniki in točke |
| `app/models`, `app/database` | tabele in povezava z bazo |
| `migrations` | spremembe tabel (migracije) |
| `tests` | testi |
| `docs` | dokumentacija |
| `.github/workflows` | samodejni testi na GitHubu |

## Več informacij

- [Kako delamo](CONTRIBUTING.md): veje, commiti in pregled kode
- [Navodila za razvijalce](https://github.com/unipredict-rpo/unipredict/wiki/Navodila-za-razvijalce): kje je kaj v kodi, testi in spremembe baze
- [Wiki](https://github.com/unipredict-rpo/unipredict/wiki): pravila igre, načrt dela in odločitve
