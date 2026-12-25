# 1.7 – Vizualni načrt in skupni gradniki

Skupni gradniki so vključeni v začetno stran, podrobnosti dogodka in profil. [Navodila za predogled](frontend.md) opisujejo testne podatke in povezavo z API-jem.

Uporabljamo sistemsko pisavo Arial ali sans-serif, modro za glavna dejanja in nevtralno ozadje. Barve obeh tem so določene v CSS spremenljivkah na začetku datoteke `app/static/css/style.css`.

## Ročni preizkus

1. Odpri `/`. Zapri prijavno okno in preveri navigacijo, filtre in kartice. Odpri kartico in preveri vprašanje, rok, začetek dogodka in kriterij za izid.
2. Razširi meni in zamenjaj temo. Po osvežitvi mora izbrana tema ostati enaka.
3. Na ozkem zaslonu odpri meni. Vsebina naj ostane na mestu. Zapri meni s tipko Escape.
4. Na dovolj nizkem zaslonu se pomakni navzdol in nato navzgor. Stranska vrstica mora na računalniku segati do dna, zgornja pa se mora ob pomiku navzgor vrniti.
5. V razvojnem načinu odpri `/dogodki/5?predogled=dogodek`. Izberi DA ali NE in vložek 100 TUM. Klikni »Predogled napovedi«. Preveri tabelo obeh izidov in zapri okno s »Prekliči«.
