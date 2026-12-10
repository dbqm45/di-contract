# Wspólny wygląd suity: tokeny, komponenty, znaki

Cała suita ma jeden wygląd według „DI Suite Design System” (zasady, komponenty powłoki, znaki aplikacji). Kanwa
„DI Suite — wspólny design v3” pokazuje ekrany, a [`PRODUCT.md`](../PRODUCT.md) wyjaśnia, dla kogo są aplikacje.
Każda aplikacja przechodzi na ten wygląd, a nowy ekran od razu w nim powstaje. Kolejność wdrażania i decyzje są w
planie `dbqm45/pdi` `docs/plan-redesign-suity.md` (zakres: `docs/plan-budowy-suity.md` §8.1a).

Ten katalog zawiera to, co przenosi wygląd między aplikacjami o różnych stosach:

| Plik | Co to jest | Skąd się bierze |
| --- | --- | --- |
| [`tokens.json`](tokens.json) | eksport tokenów z design systemu (kolory, typografia, odstępy, promienie, cienie, wysokości kontrolek) | skopiowany bez zmian |
| [`tokens.css`](tokens.css) | te same wartości jako zmienne CSS (`--canvas`, `--violet`, `--space-4`, `--radius-md` …) | generuje `tools/build_tokens.py` |
| [`components.css`](components.css) | wspólne klasy `dis-*`: powłoka, stany, przyciski, pola, tabele, ramki | generuje `tools/build_components.py` z [`components/`](components) |
| [`components.html`](components.html) | wzór HTML do klas: każda klasa użyta raz, bez skryptu i bez `style=` | pisany ręcznie, pilnowany testem |
| [`marks/`](marks) | znaki aplikacji jako SVG, nazwa pliku to identyfikator klienta w usłudze tożsamości | z kanwy, plansza „Wybrane znaki” |

Plików generowanych nie poprawiaj ręcznie. CI sprawdza oba (`--check`) i uruchamia testy.

## Tokeny

Po zmianie tokenów w design systemie:

1. podmień `tokens.json` na nowy eksport;
2. uruchom `uv run python tools/build_tokens.py`, a potem `uv run python tools/build_components.py` (komponenty
   biorą wartości z tokenów, więc zmiana koloru może obniżyć kontrast);
3. uruchom testy: `uv run --with pytest python -m pytest -q tools/test_build_tokens.py tools/test_build_components.py`.

## Komponenty

`components.css` to wspólna warstwa, a nie biblioteka: aplikacja pisze własny HTML (szablon na serwerze, React,
zwykły JavaScript) i nadaje mu klasy `dis-*`. Wzór znaczników jest w `components.html`; otwórz go w przeglądarce
prosto z dysku.

Źródła leżą w `components/`, po jednym pliku na obszar, i trafiają do `components.css` w tej kolejności:

- `base.css`: `dis-app` (czcionka, kolor, tło, obrys fokusu), nagłówki `dis-h1`–`dis-h3`, `dis-lead`, `dis-mono`,
  `dis-muted`, `dis-sr`;
- `shell.css`: `dis-shell`, menu boczne `dis-sidebar` (248 px) z przestrzenią `dis-ws`, pozycjami `dis-snav` i
  sekcją Connected, strona `dis-main`/`dis-page`, pasek górny `dis-topbar` ze ścieżką `dis-crumbs`, treść
  `dis-content`, strona poza powłoką `dis-solo`, menu zwijane na telefonie bez skryptu (`dis-menu-toggle`,
  `dis-menu-button`, `dis-menu`), przewijana tabela `dis-scroll`;
- `popover.css`: menu z `<details class="dis-menu-pop">`, ramka `dis-pop`, przełącznik aplikacji `dis-switcher`
  z kafelkami `dis-swtile`;
- `controls.css`: kafelek znaku `dis-mark-tile`, awatar `dis-avatar` (tylko ludzie), `dis-pill` w pięciu stanach
  (`ok`, `progress`, `waiting`, `problem`, `neutral`), `dis-tag`, `dis-count`, przyciski `dis-btn` (`--primary`,
  `--ghost`, `--danger`, `--danger-solid`, `--sm`) i `dis-iconbtn`, zakładki `dis-tabs`/`dis-tab`, pola `dis-field`,
  `dis-label`, `dis-hint`, `dis-input`, `dis-fieldset`;
- `content.css`: ramka `dis-frame` z kartą `dis-card`, siatka `dis-cards`, liczba `dis-stat`, tabela `dis-table`,
  lista uwagi `dis-attn`, pasek `dis-banner`, treść od AI `dis-ai`, działania formularza `dis-actions`.

Stan elementu to klasa `is-*` obok klasy komponentu: `is-active`, `is-current`, `is-locked`, `is-off`,
`is-selected`.

### Co sprawdza `build_components.py`

Arkusz ma dać się dołożyć do każdej aplikacji, więc budowanie kończy się błędem, gdy:

- selektor nie zaczyna się od klasy `dis-*` (arkusz nie zmienia niczego, czego aplikacja nie oznaczyła);
- `var(--…)` nie jest tokenem z `tokens.json` albo kolor jest wpisany wprost (`#hex`, `rgb()`, `hsl()`, nazwa
  koloru); dozwolone są token, `transparent`, `currentColor` i `color-mix()` z tokenów;
- `font-size`, `font-family`, `border-radius` lub `box-shadow` ma wartość spoza tokenów;
- pojawia się `@import`, `@font-face`, `url()` albo reguła `@` inna niż `@media`;
- kolor tekstu ma na swoim tle kontrast poniżej WCAG AA (4,5:1).

Pary do kontrastu wynikają z reguł: `color` i `background` w jednej regule to jedna para; samo tło (hover, stan)
łączy się z kolorem tekstu swojej klasy; sam kolor tekstu łączy się z tłami swojej klasy, a gdy ich nie ma, z
powierzchniami podanymi w komentarzu `/* @surface card frame */` przed regułami. `/* @decorative */` w regule
wyłącza jej kolor (dziś tylko separator ścieżki). Lista par z wynikiem: `uv run python tools/build_components.py
--pairs`. Sprawdzenie nie obejmuje kontrastu obramowań i ikon (WCAG 1.4.11) ani tekstu na tle z `color-mix()`;
to sprawdza aplikacja w przeglądarce (axe-core).

### Dodanie lub zmiana klasy

1. Zmień plik w `components/` (nowy plik dopisz do `PARTS` w `tools/build_components.py`).
2. Pokaż klasę w `components.html`: test wymaga, żeby każda klasa była tam użyta i żeby strona nie używała klas,
   których nie ma.
3. `uv run python tools/build_components.py`, potem testy jak wyżej.

Klasa wspólna dla co najmniej dwóch aplikacji trafia tutaj. Układ jednego ekranu zostaje w aplikacji, pod jej
własnym przedrostkiem (np. `ac-` w Admin Console), i też używa tylko tokenów.

## Znaki

`marks/<id>.svg`: `suite` i `suite-dark` (znak całej suity na jasnym i ciemnym kafelku) oraz po jednym znaku na
aplikację: `di-admin`, `di-agent-factory`, `di-ai-registry`, `di-assistant`, `di-channels`, `di-decision`,
`di-definition`, `di-knowledge`, `di-quality`, `di-release`, `di-release-control`, `di-team`, `sprintdeck`.
Aplikacje planowane (`di-team`, `di-assistant`, `di-ai-registry`) mają znak, bo przełącznik aplikacji pokazuje je
jako niedostępne.

Znak wstawia się jako obraz w kafelku: `<span class="dis-mark-tile"><img src="…/marks/di-release.svg" alt=""></span>`
(nazwa aplikacji stoi obok, więc `alt` jest pusty). `build_components.py` sprawdza każdy plik: tylko kształty
(`path`, `rect`, `circle`, `g`), bez skryptu, linków, stylów i tekstu, w kolorach rodziny znaków (`violet`, `teal`,
`orange`, `mark-grey`, `card`). Wyjątek: `di-knowledge` ma własny fiolet `#7a3fe0` ze znaku Knowledge Topology.
Lista plików jest stała (`MARK_NAMES`): brakujący albo dodatkowy plik to błąd.

## W aplikacji

Aplikacja przypina wersję tak jak kopię kontraktu: kopiuje pliki z wybranego commita `main` tego repo do siebie i
sprawdza zgodność w CI (wzór: `tools/design-pin.json` i `tools/sync-design.ts` w `dbqm45/di-identity`). Przypina
`tokens.css`, `components.css` i potrzebne znaki z `marks/`, ładuje `tokens.css` przed `components.css`, a własne
style po nich. Własne style używają tylko zmiennych z tokenów: nie wolno w nich wpisywać kolorów ani wartości spoza
tokenów.

Czcionki tu nie ma: aplikacja podaje Inter 400/500/600/700 z własnego serwera (`@font-face` we własnym arkuszu), a
kod składa w `ui-monospace`. Ikony stanów w `dis-pill` to `<svg>` w HTML aplikacji (14 px, `stroke="currentColor"`);
kształty pięciu stanów są w `components.html`.

Katalog leży poza `contract/`, więc jego zmiana nie wymaga nowej wersji kontraktu.
