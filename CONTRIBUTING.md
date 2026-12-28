# Kako delamo

## Pred prvim commitom

Git mora poznati tvoj naslov z GitHuba, sicer se delo ne šteje k tvojemu računu. Na <https://github.com/settings/emails> kopiraj naslov, ki se konča na `@users.noreply.github.com`, in zaženi:

```bash
git config --global user.name "Ime Priimek"
git config --global user.email "TVOJ_NASLOV"
```

Projekt zaženeš po navodilih v [README](README.md).

## Od naloge do združitve

1. Na tabli izberi svojo nalogo in jo premakni v **V delu**. Hkrati imej največ dve.
2. Iz sveže veje `main` naredi svojo. V imenu je številka naloge:

   ```bash
   git switch main
   git pull
   git switch -c feature/23-prijava
   ```
   
   Po `git pull` posodobi še okolje. Ukaza sta varna tudi, če se paketi in tabele niso spremenili:

   ```bash
   docker compose up --build -d
   docker compose exec web flask --app app db upgrade
   ```

3. Delaj v majhnih korakih in sproti shranjuj:

   ```bash
   git add .
   git status
   git commit -m "feat: dodaj obrazec za prijavo"
   git push -u origin feature/23-prijava
   ```

4. Poženi teste. Vsi morajo uspeti:

   ```bash
   docker compose exec web python -m pytest
   ```

5. Na GitHubu odpri pull request. V opis napiši `Closes #23`, izberi pregledovalca in nalogo premakni v **Pregled**. GitHub sam zažene preizkus `testi`. Če ne uspe, napako popravi v isti veji in znova naredi `git push`.
6. Ko je potrjen in je preizkus `testi` uspešen, ga združi avtor z **Merge pull request**. GitHub vejo izbriše sam, naloga pa gre v **Končano**. Če ga avtor ne združi v enem dnevu, ga lahko združi Domen ali Radovan in to sporoči na Discordu.

## Sporočila commitov

| Začetek | Kdaj |
| --- | --- |
| `feat:` | nova funkcija |
| `fix:` | popravek napake |
| `docs:` | dokumentacija |
| `test:` | testi |

## Kdo pregleda kodo

| Avtor | Pregleda |
| --- | --- |
| Dragiša | Rene |
| Ema | Vid |
| Vid | Ema |
| Tim | Domen |
| Radovan | Tim |
| Rene | Dragiša |
| Domen | Radovan |

Pregled opravimo v 24 urah. Preverimo, ali koda deluje, ali ima test in ali jo razumemo. Če določeni pregledovalec ne utegne, prosi drugega.

## Če se `main` medtem spremeni

```bash
git fetch
git merge origin/main
```

Če Git javi konflikt, se dogovori z avtorjem druge spremembe. Če nisi prepričan, vprašaj v kanalu `help`.

## Česa ne delamo

- Ne pišemo neposredno v `main`.
- Ne objavljamo gesel in datoteke `.env`.
- Tabel v bazi ne spreminja nihče razen Radovana.
- Dela drugega člana ne spreminjamo brez dogovora.
- Nov paket dodamo v `requirements.txt` s točno različico.
