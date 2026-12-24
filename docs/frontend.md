# 2.3 – Začetna stran, prijava in profil

Aplikacijo zaženi po navodilih v [README](../README.md). Začetna stran je na <http://localhost:8000/>. V razvojnem načinu odpri [predogled profila](http://localhost:8000/?predogled=profil) ali [nastavitve profila](http://localhost:8000/?predogled=profil&tab=nastavitve).

Predogled uporablja testne podatke. Prijava, registracija, ponastavitev gesla in trajno shranjevanje profila še niso povezani z API-jem. Spremembe osebnih podatkov veljajo do ponovnega nalaganja strani. Tema in izbire za obvestila se shranijo v brskalniku.

## Ročni preizkus

1. Zapri prijavno okno in kot gost preizkusi iskanje, kategorije, razvrščanje in prehod med stranmi. Klik na napoved znova odpre prijavo.
2. V registraciji in urejanju profila preizkusi vzdevka `Živa_7` in `ana-1`. Prvi je veljaven, drugi pa ne. Vzdevek mora imeti od 3 do 20 znakov. Dovoljene so črke, številke in podčrtaj.
3. V predogledu spremeni ime in shrani. Preveri ime in začetnice na profilu, v zgornji vrstici in v uporabniškem meniju. Poskusi še naložiti testno profilno sliko.
4. Preklopi med »Pregled« in »Nastavitve«. Preveri temo, izbire za obvestila in pomikanje znotraj zgodovine točk.
5. Ponovi osnovni preizkus na ozkem zaslonu in v temni temi.
