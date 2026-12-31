# Uporabniški vmesnik UniPredict

## Začetna stran, prijava in profil (naloga 2.3)

Aplikacijo zaženi po navodilih v [README](../README.md). Začetna stran je na <http://localhost:8000/>. V razvojnem načinu odpri [predogled profila](http://localhost:8000/?predogled=profil) ali [nastavitve profila](http://localhost:8000/?predogled=profil&tab=nastavitve).

Prijava, registracija, odjava in seznam fakultet uporabljajo API. Za preizkus prijave
najprej pripravi bazo in začetne podatke po navodilih v README. Predogled v razvojnem
načinu ne ustvari uporabniškega računa in ne omogoča dostopa do administracije.

Dogodki, napovedi, točke in lestvici za zdaj uporabljajo testne podatke.
Ponastavitev gesla in urejanje profila še nista povezana z API-jem. Spremembe
osebnih podatkov veljajo do ponovnega nalaganja strani. Tema in izbire za obvestila
se shranijo v brskalniku.

## Ročni preizkus

1. Zapri prijavno okno in kot gost preizkusi iskanje, kategorije, razvrščanje in prehod med stranmi. Klik na napoved odpre javne podrobnosti. Za oddajo je potrebna prijava.
2. V registraciji in urejanju profila preizkusi vzdevka `Živa_7` in `ana-1`. Prvi je veljaven, drugi pa ne. Vzdevek mora imeti od 3 do 20 znakov. Dovoljene so črke, številke in podčrtaj.
3. V predogledu spremeni vzdevek in shrani. Preveri vzdevek in prvi dve črki na profilu, v zgornji vrstici in v uporabniškem meniju. Poskusi še naložiti testno profilno sliko.
4. Preklopi med »Pregled« in »Nastavitve«. Preveri temo, izbire za obvestila in pomikanje znotraj zgodovine točk.
5. Ponovi osnovni preizkus na ozkem zaslonu in v temni temi.

## Povezava oddaje napovedi z API-jem

Na strani dogodka po nalaganju skripte event-detail.js in prijavi pokliči
`connectPrediction(stanje, oddaj)`. Začetno stanje je celo število s strežnika.
Brez povezave ostane poskusni način na `/dogodki/5?predogled=dogodek` v razvojnem okolju.

Funkcija `oddaj(eventId, { answer, stake })` naj pošlje izbiro in vložek na
`PUT /api/events/<eventId>/prediction`. Uporabi prave ID-je dogodkov iz API-ja.
Vmesnik pričakuje naslednje rezultate povezovalne funkcije (ne neposrednega odgovora PUT).

- Po potrditvi vrni `{ success: true, balance: 1050 }`. Če PUT ne vrne stanja, ga pridobi posebej.
- Če je oddaja potrjena, branje stanja pa ne uspe, vrni `{ success: true, balance: null }`. Napoved ostane potrjena.
- Ob zavrnitvi vrni `{ success: false, error: "..." }`. Ob neznanem izidu zahteve sproži izjemo.

Preveri, da se ob uspehu posodobijo navigacija, uporabniški meni in mobilni prikaz.
Ob zavrnitvi mora okno ostati odprto brez spremembe točk ali obvestila o uspehu.

Na strani `/dogodki/1?predogled=dogodek` je napoved že oddana. Ob ponovnem
odpiranju prikaži napoved prijavljenega uporabnika z vrednostma `answer` in `stake`.
Testna predloga pričakuje podatke v vrstnem redu `(category, question, count, yes_percent, prediction, criterion)`.
Če uporabnik še ni sodeloval, je `prediction` enak `None`. Ob prehodu na API uporabi
`deadline` in `starts_at` iz odgovora. Zamik 30 minut velja le za testne podatke.

Na odprti strani ob izteku roka izgine obrazec za oddajo ali poziv k prijavi.
Če je predogled odprt, se zapre tudi med držanjem gumba. Že poslano zahtevo
dokonča strežnik, ki mora rok vedno preveriti tudi sam.

## Ročni preizkus dogodkov in napovedi

1. Na začetni strani izberi vsako od petih kategorij. Preveri tudi iskanje, razvrščanje in prehod na naslednjo stran. Izberi »Vse« za ponastavitev filtra.
2. Kot gost odpri `/dogodki/5`. Podrobnosti so javne, gumb »Prijavi se« odpre prijavo.
3. V razvojnem načinu dodaj `?predogled=dogodek`. Vložek 75 TUM ni veljaven. Pri 100 TUM preveri izplačilo 200 TUM, dobiček 100 TUM in izgubo 100 TUM.
4. Gumb spusti pred iztekom dveh sekund. Obvestilo se ne sme prikazati. Nato ga drži dve sekundi in s klikom na obvestilo odpri seznam. Poskusna potrditev se ne shrani.
5. Preveri še dogodke 1 (že oddana napoved), 2 (čaka na izid), 3 (izid z virom), 4 (razveljavljen) in 11 (prihodnji teden). Pri nobenem ni obrazca za ponovno ali prezgodnjo oddajo.

V testnem prikazu se termini določijo glede na tekoči teden v časovnem pasu
`Europe/Ljubljana`. Teden določa rok za oddajo, tudi če se dogodek začne v naslednjem tednu.
Časi v atributih `datetime` so v UTC. Končno veljavnost oddaje preveri strežnik.

## Lestvici (naloga 3.7)

Prijavi se kot študent in v meniju izberi **Lestvica**. V razvojnem načinu
lahko brez prijave odpreš [tedensko lestvico](http://localhost:8000/lestvica?predogled=lestvica),
[sezonsko lestvico](http://localhost:8000/lestvica?predogled=lestvica&period=season)
ali [lestvico fakultet](http://localhost:8000/lestvica?predogled=lestvica&group=faculties).

1. V tedenskem predogledu si deliš 5. mesto s 1.250 TUM (+250). Naslednje mesto je 7. Razpoložljivo stanje v meniju je 1.100 TUM, ker sta v odprtih napovedih še vložka 50 in 100 TUM.
2. Izberi »Sezona«. Primer prikazuje drugi teden sezone, 2. mesto in 2.750 TUM (+750). Preklop obdobja ne spremeni razpoložljivega stanja.
3. Izberi »Fakultete«. Prikazana je samo sezonska lestvica po povprečnem dobičku. V predogledu je FERI druga (+287,50 TUM). Za uvrstitev so potrebni vsaj trije aktivni študenti. Če tvoje fakultete med uvrščenimi ni, se nad lestvico izpiše obvestilo.
4. Preveri še vrnitev na »Študenti«, izbrano obdobje, prikaz na telefonu in temno temo. Administrator vidi obe lestvici brez osebne uvrstitve.
5. Brez napovedi ima študent začetne točke in dobiček 0. Na profilu in v »Moje napovedi« se prikaže povezava do dogodkov. Če je celotna lestvica prazna, se v tabeli izpiše obvestilo.

Pri povezavi z API-jem zamenjaj testne vrstice iz `app/demo_rankings.py`.
Osebno vrstico poišči po `user_id`, fakulteto po `faculty_id`. Za oznako
lastne vrstice uporabi isti objekt iz seznama. Mesto, točke, dobiček in
povprečje naj določi strežnik.

## Administracija (naloga 3.7)

Prijavi se z računom `admin@unipredict.local` in geslom, ki je veljalo ob ustvarjanju
začetnih podatkov. Odpri **Administracija** v stranskem
meniju ali na strani dogodka. Pot `/administracija` preveri vlogo na strežniku.
Gost dobi odgovor 401, študent 403. Administrator nima obrazca za oddajo napovedi.

Do povezave z API-jem se spremembe izvajajo samo v pomnilniku odprte strani.
Ponovno nalaganje obnovi testne primere. Podatki v bazi in točke se ne spremenijo.

1. Ustvari dogodek s prihodnjim rokom. Rok je lahko enak začetku, ne sme pa biti poznejši. Novi dogodek brez napovedi uredi ali izbriši.
2. Preveri dogodek 1. Zaradi napovedi so vprašanje, rok in začetek zaklenjeni. Izbris ni na voljo. Preizkusi preklic in potrditev razveljavitve.
3. Pri dogodku 2 po roku izberi DA ali NE in dodaj vir ali pojasnilo. Pri dogodku 3 popravi izid. Pri dogodku 4 (razveljavljen) ni dejanj.
4. Na telefonu preizkusi še iskanje, filtre in obrazce v temni temi.

Pri povezavi z API-jem zamenjaj testni seznam in funkcijo `saveDemoAction` v
`administration.js`. Uporabi prave ID-je dogodkov in kategorij, čase v UTC
ter žeton CSRF. Po potrditvi znova preberi podatke. Ob napaki naj obrazec
ostane odprt. Pravice, rok in dovoljene spremembe mora preveriti tudi strežnik.

## Moje napovedi (naloga 3.7)

Stran je dostopna študentu iz stranskega menija, uporabniškega menija in profila.
V razvojnem načinu jo lahko preveriš tudi s [testnimi napovedmi](http://localhost:8000/moje-napovedi?predogled=napovedi).
Predogled prikazuje že pripravljene primere. Poskusna oddaja ne doda vrstice.

1. Primerjaj število napovedi in uspešnost s profilom. Uspešnost upošteva samo pravilne in napačne napovedi. Skupni izid je neto dobiček, stanje v meniju pa upošteva tudi vložke za tekoči teden.
2. Preveri »Aktivne« (tudi tiste, ki čakajo na izid) in »Zaključene« (tudi razveljavljene z izidom 0 TUM). Filtri ne spreminjajo osebne statistike.
3. Poišči »kosarkar«, poskusi iskanje brez zadetkov, zamenjaj vrstni red in preveri drugo stran. Klikni vrstico in primerjaj izbiro in vložek s podrobnostmi.
4. Preveri kartice na ozkem zaslonu in v temni temi. Pri povezavi s profilnim API-jem nadomesti testno zgodovino iz `demo_prediction_stats` s podatki prijavljenega študenta, urejenimi po času oddaje.
