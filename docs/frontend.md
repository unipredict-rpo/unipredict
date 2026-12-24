# 2.3 – Začetna stran, prijava in profil

Aplikacijo zaženi po navodilih v [README](../README.md). Začetna stran je na <http://localhost:8000/>. V razvojnem načinu odpri [predogled profila](http://localhost:8000/?predogled=profil) ali [nastavitve profila](http://localhost:8000/?predogled=profil&tab=nastavitve).

Predogled uporablja testne podatke. Prijava, registracija, ponastavitev gesla in trajno shranjevanje profila še niso povezani z API-jem. Spremembe osebnih podatkov veljajo do ponovnega nalaganja strani. Tema in izbire za obvestila se shranijo v brskalniku.

## Ročni preizkus

1. Zapri prijavno okno in kot gost preizkusi iskanje, kategorije, razvrščanje in prehod med stranmi. Klik na napoved odpre javne podrobnosti. Za oddajo je potrebna prijava.
2. V registraciji in urejanju profila preizkusi vzdevka `Živa_7` in `ana-1`. Prvi je veljaven, drugi pa ne. Vzdevek mora imeti od 3 do 20 znakov. Dovoljene so črke, številke in podčrtaj.
3. V predogledu spremeni ime in shrani. Preveri ime in začetnice na profilu, v zgornji vrstici in v uporabniškem meniju. Poskusi še naložiti testno profilno sliko.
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
odpiranju dogodka naj zadnji element podatkov dogodka vsebuje uporabnikovo
napoved z vrednostma `answer` in `stake` oziroma `None`, če še ni sodeloval.

Na odprti strani ob izteku roka izgine obrazec za oddajo ali poziv k prijavi.
Če je predogled odprt, se zapre tudi med držanjem gumba. Že poslano zahtevo
dokonča strežnik, ki mora rok vedno preveriti tudi sam.
