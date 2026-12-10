# Wspólny wygląd suity: tokeny, komponenty, znaki, ikony, czcionka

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
| [`icons/`](icons) | ikony, których potrzebują wspólne klasy: pięć stanów, menu, strzałka, siatka aplikacji, iskra AI | kształty z Admin Console (`dbqm45/di-identity`) |
| [`fonts/`](fonts) | Inter 4.001 (zmienna, grubości 100–900) jako dwa pliki `woff2` i licencja `OFL.txt` | te same pliki co w `dbqm45/di-identity` 0.1.37 |

Plików generowanych nie poprawiaj ręcznie. CI sprawdza oba (`--check`) i uruchamia testy; `build_components.py`
sprawdza przy tym znaki, ikony i pliki czcionki.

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

## Ikony

`icons/<nazwa>.svg`: ikony, bez których wspólne klasy nie mają sensu. Ikony pozycji menu i ekranów aplikacji zostają
w aplikacji.

| Ikona | Gdzie |
| --- | --- |
| `ok`, `progress`, `waiting`, `problem`, `neutral` | stan w `dis-pill` (zawsze ikona i słowo) oraz w `dis-attn__icon` |
| `menu` | przycisk menu na telefonie (`dis-menu-button`) |
| `chevron` | rozwijanie: przestrzeń (`dis-ws`), menu |
| `grid` | przycisk przełącznika aplikacji w pasku górnym |
| `spark` | etykieta treści od AI (`dis-ai__label`) |

Ikonę wstawia się **w treść HTML**, a nie jako `<img>`: jest rysowana kreską w kolorze `currentColor`, więc bierze
kolor tekstu elementu, w którym stoi (zielony w `dis-pill--ok`, fioletowy w `dis-ai__label`). Jako obraz byłaby
zawsze czarna. Aplikacja bierze z pliku wszystko między `<svg …>` a `</svg>` i dodaje rozmiar oraz
`aria-hidden="true"`, bo znaczenie niesie słowo obok:

```html
<span class="dis-pill dis-pill--ok"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor"
  stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg><span>Passed</span></span>
```

Rozmiary we wzorze: 14 px w `dis-pill` i `dis-ai__label`, 16 px przy `chevron`, 20 px w `dis-attn__icon`, w
przyciskach (`dis-iconbtn`) i w menu.
Przycisk z samą ikoną ma nazwę w `title` albo `aria-label`.

Każdy plik ma ten sam element główny (`ICON_ROOT` w `tools/build_components.py`: pole 24 × 24, `fill="none"`,
`stroke="currentColor"`, kreska 2, zaokrąglone końce) i pod nim tylko `path`, `circle` i `rect` z samą geometrią.
Ikona nie ma więc własnego koloru, stylu, tekstu, linku ani skryptu. Lista plików jest stała (`ICON_NAMES`), a test
wymaga, żeby `components.html` pokazywał każdą ikonę dokładnie tak, jak ma ją plik.

Nowa ikona trafia tutaj, gdy potrzebuje jej wspólna klasa: dodaj plik, dopisz nazwę do `ICON_NAMES` i pokaż ikonę w
`components.html`.

## Czcionka

`fonts/inter-latin.woff2` i `fonts/inter-latin-ext.woff2` to Inter 4.001 jako czcionka zmienna (oś `wght` 100–900):
jeden plik na zakres znaków obsługuje wszystkie grubości z tokenów (400, 500, 600, 700). Polskie znaki są w
`latin-ext`. `fonts/OFL.txt` to licencja (SIL Open Font License 1.1) i idzie razem z plikami.

Aplikacja podaje pliki z własnego serwera (nic z obcego hosta, CSP `font-src 'self'`) i sama pisze `@font-face`, bo
adres pliku jest jej sprawą. `components.css` nie ma `@font-face`. Reguły, z własnym adresem w `url()`:

```css
@font-face { font-family: Inter; font-style: normal; font-weight: 100 900; font-display: swap;
  src: url(/assets/fonts/inter-latin.woff2) format("woff2");
  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329,
    U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }
@font-face { font-family: Inter; font-style: normal; font-weight: 100 900; font-display: swap;
  src: url(/assets/fonts/inter-latin-ext.woff2) format("woff2");
  unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329,
    U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C0, U+2113, U+2C60-2C7F, U+A720-A7FF; }
```

Dzięki `unicode-range` przeglądarka pobiera `latin-ext` tylko wtedy, gdy strona ma znak spoza `latin`. Kursywy nie
ma: wygląd suity jej nie używa. Kod składa się w `ui-monospace` z systemu (`--font-mono`), bez pliku.

Plików nikt nie edytuje, więc sprawdzeniem jest ich SHA-256 w `FONT_FILES` (`tools/build_components.py`): zmieniony,
brakujący albo dodatkowy plik to błąd. Nową wersję Inter podmienia się razem z wpisem w `FONT_FILES`.

## W aplikacji

Aplikacja przypina wersję tak jak kopię kontraktu: kopiuje pliki z wybranego commita `main` tego repo do siebie i
sprawdza zgodność w CI (wzór: `tools/design-pin.json` i `tools/sync-design.ts` w `dbqm45/di-identity`). Przypina
`tokens.css`, `components.css`, `fonts/` oraz potrzebne znaki z `marks/` i ikony z `icons/`, ładuje `tokens.css`
przed `components.css`, a własne style (z `@font-face`) po nich. Własne style używają tylko zmiennych z tokenów: nie
wolno w nich wpisywać kolorów ani wartości spoza tokenów.

Katalog leży poza `contract/`, więc jego zmiana nie wymaga nowej wersji kontraktu.
