# Lista zadań - Najlepsi piłkarze

## Metodologia (ustalona z użytkownikiem) - WDROŻONE
- [x] Obrońca 1 pkt za 3 gole (było 2).
- [x] MŚ 1. miejsce 12 (było 10). Liga Mistrzów zwycięstwo 8 (było 7).
- [x] ME 1. miejsce 10 (było 9): wagi 10 / 7 / 5.
- [x] Copa America = połowa wag ME (5 / 3,5 / 2,5). Kategoria `copa`.
- [x] Liga Konferencji = połowa Pucharu UEFA (2,5 / 1,5). Kategoria `conference`.
- [x] Tylko ligi top-7 (Anglia, Hiszpania, Włochy, Niemcy, Francja, Portugalia, Holandia) -
      występy, gole i tytuły. Reszta (saudyjska, MLS, brazylijska, katarska, japońska, austriacka,
      szwajcarska, szkocka, turecka, bułgarska...) nie liczy się wcale. Puchar Konfederacji: nie liczymy.
- [x] Nowe konkurencje mapowane na najbliższy odpowiednik (Klubowe MŚ -> Interkontynentalny itd.).

## Dane - KOMPLETNE
- [x] 110 piłkarzy, wszyscy sklasyfikowani (0 w uzupełnianiu).
- [x] Wszyscy w jednolitym modelu `counts` (legacy zdekodowane).
- [x] Występy/gole doprecyzowane do samych top-lig (wszystkie rozgrywki + reprezentacja).

## Strona - WDROŻONE
- [x] Miniatury zdjęć z Wikipedii (108/110; Deco i Xavi bez - Wikipedia nie oddaje miniatury),
      awatar w wierszu/podium/szczegółach, kliknięcie = powiększenie (lightbox).
- [x] Rozbicie punktów pokazuje derywację ("3 mistrzostwa x 5 = 15").
- [x] Rozwijany opis metodologii i historii u dołu.
- [x] Sortowanie po pozycji (pełne nazwy), występach, golach, punktach.
- [x] Sortowanie ulepszone: pozycja w kolejności boiskowej (GK->OBR->POM->NAP, nie alfabetycznie);
      wskaźniki na WSZYSTKICH kolumnach (przyciemniony ▾ = sortowalna, aktywna ▼/▲ na zielono).

## README - WDROŻONE
- [x] Pełny opis: po co, jak, historia (Tomasz + Emil), metodologia.

## Publikacja - DZIAŁA
- [x] GitHub Pages + subdomena najlepsipilkarze.tomaszkwietniewski.pl (HTTPS).

## Trofea, audyt i rozbicie - WDROŻONE (kompletne 110/110)
- [x] "Trofea i lata" w rozwinięciu piłkarza: przy każdej kategorii KLUBY i LATA (rok = zakończenie sezonu),
      grupowane per klub, tylko top-ligi; przegrane finały LM z tagiem "(finał)". Zebrane dla WSZYSTKICH 110.
- [x] AUDYT counts wg Wikipedii (źródło prawdy) - poprawione liczby trofeów wszystkich 110. Top-28 ręcznie,
      reszta subagentami (10 partii wg scratchpad/REGULY_AUDYTU.md), każda walidowana tools/merge_detail.py.
- [x] Rozbicie występów i goli na KLUB vs REPREZENTACJA (pola natApp/natGoals; klub = różnica). 110/110.
- [x] Znacznik AKTYWNYCH (pole active) - zielona pulsująca kropka + notka; 28 wciąż grających.
- [x] Calciopoli: odjęto Interowi Scudetto 2005/06 (Figo, Zanetti, Verón) - spójnie z odjęciem Juventusowi.
- [x] Cachebust przy fetch players.json (świeże dane po deploy).

## Zrobione dodatkowo
- [x] Zdjęcia self-hostowane w public/img/ (110/110, w tym Deco i Xavi z plików usera).
- [x] Występy/gole = wszystkie rozgrywki, tylko top-ligi + reprezentacja.

## Aktualizacja po MŚ 2026 (20.07.2026) - WDROŻONE
- [x] **Procedura aktualizacji** spisana: `spec/PROCEDURA-AKTUALIZACJI.md` (kalendarz + kroki + bramki
      jakości) oraz `tools/REGULY_AUDYTU.md` (reguły mapowania trofeów, prompt dla agentów).
- [x] MŚ 2026 (Hiszpania - Argentyna 1:0 po dogrywce, 3. Anglia, 4. Francja): mistrzostwo, finał
      i półfinały naniesione; występy/gole w kadrze zaktualizowane po turnieju.
- [x] "Przetrzepanie" 28 aktywnych: audyt trofeów wg świeżych sekcji Honours + weryfikacja udziału
      w kadrach turniejów. Wyłapane stare luki, m.in. półfinały MŚ/ME (Neuer 2010, Kane 2018,
      van Dijk ME 2024, Suárez i Cavani MŚ 2010, Neymar MŚ 2014) i superpuchary (Neymar, CR7).
- [x] **Podia nagród** (2. i 3. miejsce Złotej Piłki i nagrody FIFA) - dotąd niekompletne, teraz
      pobierane automatycznie z Wikipedii przez `tools/fetch_awards.py --apply` (27 poprawek).
- [x] 15 nowych piłkarzy powyżej progu 100 pkt (m.in. Müller, Alaba, Matthäus, Marquinhos, Robben,
      van Basten, Gullit) wraz ze zdjęciami. Razem 125 piłkarzy, 35 aktywnych.
- [x] Wagi punktacji czytane przez skrypty wprost ze `scoring.js` (`tools/scoring_weights.py`) -
      koniec z rozjeżdżającymi się replikami. Ścieżki w tools/ liczone od repo (działa w git worktree).

## Rozszerzenie rankingu (21.07.2026) - WDROŻONE
- [x] Lautaro Martínez dodany (98,3 pkt) na wyraźną prośbę usera, mimo progu 100.
- [x] Przejrzano ~40 dalszych kandydatów (bramkarze, obrońcy, pomocnicy, napastnicy). Weszło 21
      powyżej progu 100 pkt: Scholes 144, Chiellini, Thiago, Bonucci, Khedira, Evra, Vidal, David Silva,
      Agüero, Varane, Fàbregas, Mascherano, Jordi Alba, Verratti, Valdés, Higuaín, Isco, Walker, Matuidi,
      Rakitić, Courtois. Poniżej progu (nie dodani): Ederson 98, Stanković, Čech, Alexis, Makélélé, Özil,
      Sneijder, Pogba, Cambiasso, Džeko, Sterling, Rüdiger, Alisson.
- [x] **Granica epok**: dodano Maradonę i Platiniego (decyzja usera). Platini 137,8 (top-32).
      Maradona 64,9 (ok. 135. miejsca) - system premiuje kolekcję tytułów w top-ligach i Ligę Mistrzów,
      a nie profil "geniusz + MŚ + Napoli", więc wypada nisko. Reszta legend sprzed 1990 (Cruyff,
      Beckenbauer, Gerd Müller, Di Stéfano...) świadomie POZA rankingiem - to wybór, nie przeoczenie.
- [x] Razem 149 piłkarzy, 41 aktywnych.

## Audyt półfinałów reprezentacji u nieaktywnych (21.07.2026) - WDROŻONE
- [x] Półfinały MŚ/ME (3./4. miejsce = semi) rzadko są w sekcji Honours, więc stare counts miały luki.
      Weryfikacja turniej-po-turnieju (4 subagenci, potwierdzenie obecności w kadrach) poprawiła 21 graczy:
      ME 1996 Francja (Thuram, Deschamps, Desailly, Lizarazu, Blanc), Holandia (de Boer +3 ME, Stam,
      Kluivert, van Nistelrooy, Bergkamp), Niemcy (Kroos -> top 10, Schweinsteiger), Nedved, Bale,
      Shearer, Deco, Godín. Przy okazji brakujące FINAŁY: Vieira (MŚ 2006), Inzaghi (ME 2000),
      Dunga (MŚ 1998 + Copa 1995), Zanetti (Copa 2004/2007).
- [x] Weryfikacja ochroniła przed błędami: odrzucono Zanetti Copa 1995 (Argentyna odpadła w ćwierćfinale,
      4. miejsce = USA), Cafu Copa 1995 (nie w kadrze), Verón Copa 2004 (poza kadrą w erze Bielsy).
      LEKCJA: przesłanka o "Copa 1995 Argentyna 4. miejsce" była moim błędem - subagent go wychwycił.

## Audyt projektu i utwardzenie (25.07.2026) - WDROŻONE
Pełny przegląd kodu, danych, narzędzi i dokumentacji. Raport ze wszystkimi znaleziskami:
`docs/audyt-2026-07-24.md` (folder lokalny, poza repo).
- [x] **Bramka CI**: `deploy-pages.yml` odpala testy przed publikacją i na każdym PR (`package.json`
      -> `npm test` = testy JS + testy narzędzi + parity). Wcześniej push na main publikował bez
      żadnego sprawdzenia, a wszystkie bramki jakości były tylko lokalne.
- [x] **Koniec kopii wag**: `metodologia.html` ładuje `scoring.js` i renderuje tabelę wag z `LEAGUE_MULT`
      (miała własną, ręcznie przepisaną tablicę). `fetch_awards.py` i `integrate_batch.py` biorą wagi
      z `scoring_weights` - kopia w `integrate_batch.py` była JUŻ rozjechana (euro 9 vs 10, copa 4,5 vs 5)
      i cicho zaniżała ranking wypisywany po wpięciu batcha.
- [x] **Guardy mnożnika ligi**: gracz z krajowymi trofeami bez `byLeague` dostawał pełne 5 pkt bez
      mnożnika i nikt by tego nie zauważył. Teraz: ostrzeżenie w `scorePlayer`, test smoke na realnych
      danych blokuje taki stan, a `scoring_weights.load_league_mult` rzuca błąd zamiast cicho zwracać `{}`.
- [x] **Testy narzędzi** (`test/tools.test.py`, 37 asercji): walidacje `merge_detail` dla 4 rodzin
      kategorii (w tym pułapka "ł" w NFKD), mapowanie klub->liga, parser wag, integralność `players.json`.
- [x] **Zdjęcia i cache**: miniaturki WebP 208 px (`tools/make_thumbs.py`) - awatary 13 MB -> ~1 MB,
      oryginał tylko w lightboksie; `players.json` z ręczną wersją `DATA_V` zamiast `Date.now()`
      (dotąd 272 KB pobierane od nowa przy KAŻDYM wejściu).
- [x] **Źródła dla kohorty legacy**: `tools/fetch_sources.py` uzupełnił `source` u 25 graczy (m.in.
      Maldini na 3. miejscu nie miał linku). Dry-run wyłapał 3 błędy - wyszukiwarka Wikipedii podsuwa
      KREWNYCH (Paolo Maldini -> syn Daniel, Zidane -> syn Luca), stąd wymóg pełnej nazwy w tytule.
      Teraz 150/150 ma źródło, wszystkie unikalne.
- [x] **Dostępność i UX**: sortowanie i rozwijanie wierszy z klawiatury (`aria-sort`, `aria-expanded`),
      lightbox jako dialog z powrotem fokusu, folding diakrytyków w szukajce ("modric" znajduje Modricia),
      favicon i meta OG, stan widoku w URL (`?pos=&sort=&dir=&q=`) z obsługą Wstecz/Dalej.
- [x] Usunięte martwe UI (sekcja WIP, znacznik weryfikacji, `sizedPhoto`), `tmp/` w `.gitignore`,
      e-mail usunięty z User-Agent starych skryptów, procedura aktualizacji przepisana na aktualne
      narzędzia (`add_players` zamiast `integrate_batch`, `build_league_split`, `make_thumbs`).

## Audyt i usprawnienia T3 Code / Gemini (02.12.2026) - WDROŻONE
- [x] **Pipeline narzędzi (`tools/`)**: wspólny moduł `tools/common.py` (ścieżki, `norm`/`slug` z `ł->l`,
      atomowy zapis JSON), `argparse` w skryptach, twarda blokada `--from-year` + `--apply` w `fetch_awards.py`,
      reguła „wszystko albo nic" w `merge_caps.py`, dwukierunkowa walidacja `detail <-> counts` w `merge_detail.py`
      i `add_players.py` z automatycznym przeliczaniem `byLeague` (także przed progiem `--min-points`),
      granice słów w regexach `build_league_split.py`, konwersja do prawdziwego RGB JPEG w `fetch_photos.py`,
      usunięcie 4 archiwalnych skryptów legacy.
- [x] **Dane i obrazy**: przekonwertowane 2 pliki PNG-jako-JPG (`andrij-szewczenko.jpg`, `lamine-yamal.jpg`
      z ~270 KB do ~35 KB), usunięte robocze/nieaktualne pola `notes` z publicznego `players.json`,
      ujednolicone nazwy klubów w `detail` (52 wpisy: `Paris Saint-Germain`, `PSV Eindhoven`, `AS Roma`,
      `AS Monaco`, `Sporting CP`, `Real Zaragoza`), ujednolicona reguła Calciopoli 2006 w `metodologia.html`.
- [x] **Frontend, a11y i SEO**: poprawione polskie znaki w etykietach `CATEGORIES` (`scoring.js`),
      naprawione sortowanie kolumny `#` i domyślne kierunki w URL (`?sort=name`), `localeCompare(..., "pl")`,
      czysty escape `\u0300-\u036f` w `fold()`, lazy-rendering detali wiersza + jednorazowy render podium/meta,
      `<main>`, spójne nagłówki, dostępny z klawiatury lightbox z przyciskiem `×` i focus trapem,
      klikalna/dotykowa macierz mistrzów w `metodologia.html`, wspólny `public/common.css`,
      `public/og-image.png`, `robots.txt`, `sitemap.xml`, usunięty martwy CSS/JS.
- [x] **Testy i higiena repo**: rozszerzone `test/scoring.test.js` (25 asercji) i `test/tools.test.py` (55 asercji,
      m.in. pełna walidacja `detail <-> counts` na 150 graczach, weryfikacja magic bytes JPEG, zgodność `?v=`
      w HTML, matematyka ENC w `metodologia.html`), posprzątane stare worktree i zmergowane gałęzie `claude/*`.

## Opcjonalne / na przyszłość
- [ ] Dokładniejsza weryfikacja występów/goli co do meczu (kosmetyka, ~1 pkt różnicy).
- [ ] Jeśli user zechce jeszcze szerzej: kolejni kandydaci ~90-100 pkt (Ederson, Stanković, Čech,
      Alexis Sánchez) i ewentualnie pełne otwarcie na legendy lat 50.-80.
- [ ] Ewentualnie audyt brakujących copa WIN/FINAL u Brazylijczyków/Argentyńczyków (np. czy ktoś
      nie pomija Copa América, w której był w kadrze mistrza) - przy okazji semi wyszło kilka finałów.
