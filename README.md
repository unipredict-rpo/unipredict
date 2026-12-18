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

2. Kopiraj nastavitve in v datoteki `.env` zamenjaj obe vrednosti `zamenjaj`. V geslu uporabi samo črke in številke.

   ```bash
   cp .env.example .env
   ```

3. Zaženi aplikacijo:

   ```bash
   docker compose up --build
   ```

4. Odpri <http://localhost:8000>. Povezavo z bazo preveriš na <http://localhost:8000/api/health>, kjer mora pisati `"database": "ok"`.

Aplikacijo ustaviš s Ctrl + C.

## Pogosti ukazi

| Ukaz | Kaj naredi |
| --- | --- |
| `docker compose up -d` | zažene aplikacijo v ozadju |
| `docker compose logs -f web` | prikaže izpis aplikacije |
| `docker compose exec web python -m pytest` | požene teste, aplikacija mora teči |
| `docker compose down` | ustavi aplikacijo, podatki ostanejo |
| `docker compose down -v` | ustavi aplikacijo in **izbriše vse podatke v bazi** |

Spremembe kode so vidne takoj. Po spremembi `requirements.txt` ali `Dockerfile` znova zaženi `docker compose up --build`.

## Pogoste težave

| Težava | Rešitev |
| --- | --- |
| `Cannot connect to the Docker daemon` | zaženi Docker Desktop |
| `port is already allocated` | vrata 8000 uporablja drug program, zato ga zapri |
| baza zavrne geslo po spremembi `.env` | zaženi `docker compose down -v` in nato `docker compose up`, podatki se izbrišejo |

## Zgradba

| Mapa | Vsebina |
| --- | --- |
| `app/templates`, `app/static` | strani, videz in JavaScript |
| `app/api` | REST API |
| `app/services` | pravila igre, uporabniki in točke |
| `app/models`, `app/database` | tabele in povezava z bazo |
| `tests` | testi |
| `docs` | dokumentacija |
