# Wspólny wygląd suity: tokeny

Cała suita ma jeden wygląd według „DI Suite Design System” (zasady, komponenty powłoki, znaki aplikacji). Kanwa
„DI Suite — wspólny design v3” pokazuje ekrany, a [`PRODUCT.md`](../PRODUCT.md) wyjaśnia, dla kogo są aplikacje.
Każda aplikacja przechodzi na ten wygląd, a nowy ekran od razu w nim powstaje. Kolejność wdrażania jest w planie
budowy suity (`dbqm45/pdi`, `docs/plan-budowy-suity.md` §8).

Ten katalog zawiera wartości, które przenoszą wygląd między aplikacjami o różnych stosach:

- [`tokens.json`](tokens.json): eksport tokenów z design systemu (kolory, typografia, odstępy, promienie, cienie,
  wysokości kontrolek), skopiowany bez zmian;
- [`tokens.css`](tokens.css): te same wartości jako zmienne CSS (`--canvas`, `--violet`, `--space-4`, `--radius-md`,
  `--font-sans`, `--text-body-size` …). Nazwy są takie same jak w komponentach design systemu (`bundle.css`, klasy
  `dis-*`), więc aplikacja z `tokens.css` może użyć tych klas bez zmian.

`tokens.css` generuje `tools/build_tokens.py`, więc nie poprawiaj go ręcznie. Po zmianie tokenów w design systemie
wykonaj trzy kroki:

1. podmień `tokens.json` na nowy eksport;
2. uruchom `uv run python tools/build_tokens.py`;
3. uruchom `uv run --with pytest python -m pytest -q tools/test_build_tokens.py`. Testy sprawdzają między innymi
   kontrast WCAG AA tekstu na jego tle.

CI sprawdza, czy `tokens.css` odpowiada `tokens.json` (`build_tokens.py --check`).

## W aplikacji

Aplikacja przypina wersję tak jak kopię kontraktu: kopiuje `tokens.css` z wybranego commita lub tagu `main` tego
repo do siebie i ładuje go przed własnymi stylami. Własne style używają tylko tych zmiennych: nie wolno w nich wpisywać
kolorów ani wartości spoza tokenów. Font: Inter 400/500/600/700, kod w `ui-monospace`.

Katalog leży poza `contract/`, więc jego zmiana nie wymaga nowej wersji kontraktu.
