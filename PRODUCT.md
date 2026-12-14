# PRODUCT.md — Delivery Intelligence Suite

Trwały kontekst produktu dla pracy projektowej nad interfejsami suity. Opisuje, dla kogo i po co są aplikacje, nie
jak wyglądają (wygląd: „DI Suite Design System” i kanwa „DI Suite — wspólny design v3”, tokeny w [`design/`](design/README.md)). Stan: 2026-12-05, wydanie
suity 2026.11.

## Czym jest suita

Delivery Intelligence Suite prowadzi zmianę w oprogramowaniu od zgłoszenia problemu przez decyzję do skutku, który
odczuwają użytkownicy. Agenci AI wykonują dużą część pracy, ale ludzie decydują na bramkach. Każda aplikacja odpowiada
na jedno pytanie:

| Aplikacja | Repozytorium | Pytanie, na które odpowiada |
|---|---|---|
| DI Decision | dbqm45/pdi | Co postanowiliśmy, kto zatwierdził i co z tego wyszło? (zgłoszenia, triaż, bramki, rejestr decyzji, ślad zmiany) |
| DI Definition | dbqm45/ci_for_sdlc | Czy wiemy, co budujemy? Czy Jira, Confluence i Figma mówią to samo? |
| DI Agent Factory | dbqm45/tf | Kto (który agent) buduje i za ile? |
| DI Release | dbqm45/evdt-service-shipscope | Co jest wdrożone i co naprawdę widzą użytkownicy? |
| DI Release Control | dbqm45/evdt-shipscope-flags | Jak bezpiecznie włączyć funkcję per usługa i środowisko? |
| DI Quality | dbqm45/qa-platform (CLI `qa`), dbqm45/di-quality (strona w suicie) | Czy to działa i na jakiej podstawie? |
| DI Team | (planowana; znak i ekrany w kanwie v3) | Co zespół i jego agenci robią teraz? |
| DI Knowledge | dbqm45/knowledge-topology | Co organizacja wie i jak spójna jest ta wiedza? |
| DI Assistant | (planowana) | Odpowiedź z cytatami dla osób spoza IT |
| DI AI Registry | (planowana) | Jakie systemy AI działają, z jaką klasą ryzyka i wartością? |
| DI Admin Console | dbqm45/di-identity | Ludzie, agenci, role i połączenia całej suity |
| DI Channels | dbqm45/di-channels | Suita w Slacku (i innych komunikatorach) |
| SprintDeck | dbqm45/sprintdeck | Pokoje estymacji i ryzyka; poza suitą, ten sam wygląd |

Wspólne fundamenty: kontrakt danych i zdarzeń (dbqm45/di-contract), wspólne logowanie (di-identity, OIDC), szablon
usługi (dbqm45/di-service-template).

## Dla kogo

- **Product Owner / analityk** (np. Anna): zatwierdza bramki, rozstrzyga konflikty źródeł, ocenia skutek zmiany.
- **Inżynier, właściciel usługi lub flagi** (np. Marek): wdraża, włącza flagi, sprawdza dryf między środowiskami.
- **QA** (np. Kasia): przebiegi testów i dowody dla bramek.
- **Lider zespołu / architekt**: decyzje, autonomia agentów, koszt AI.
- **Administrator organizacji**: dostęp ludzi i agentów do aplikacji.
- **Osoby spoza IT** (dyspozytor, obsługa): pytają DI Assistant, nie widzą reszty.

Kontekst pracy: firma z wieloma zespołami produktowymi (domena przykładowa: ładowanie pojazdów elektrycznych, OCPP),
praca przy biurku na dużym ekranie, wiele aplikacji otwartych naraz, powiadomienia także w Slacku.

## Tryb powierzchni

Prawie wszystko to **Operate**: aplikacje, pulpity, skrzynki, ustawienia. Liczy się skanowanie, spójność między
aplikacjami i znane wzorce. Marka żyje w detalach: znakach aplikacji, kolorach stanów, jakości typografii.
**Read**: dokumentacja i opisy decyzji. **Persuade**: tylko ewentualna strona suity, poza zakresem tego pliku.

## Zasady projektowe

1. **Jedna suita, nie dziesięć aplikacji.** Ta sama powłoka (menu boczne, pasek górny, przełącznik aplikacji,
   powiadomienia, wyszukiwanie), te same komponenty i te same stany w każdej aplikacji.
2. **Człowiek decyduje, agent proponuje.** To, co czeka na decyzję człowieka, jest zawsze widoczne i ma jedno główne
   działanie (czarny przycisk). Praca agenta jest oznaczona, nigdy udawana jako ludzka.
3. **Stan zawsze z ikoną i słowem.** Pięć stanów: gotowe, w toku, czeka, problem, neutralny. Nigdy sam kolor.
4. **Ślad i źródła.** Każda liczba i każde twierdzenie ma źródło, do którego da się przejść (zgłoszenie, decyzja,
   wdrożenie, cytat).
5. **Spokojnie i gęsto, nie krzykliwie.** Jasne tło, białe karty, jeden akcent, dużo informacji czytelnie ułożonej.

## Głos i język

- Interfejs po angielsku; dokumentacja projektowa po polsku.
- Krótko, konkretnie, z liczbami i kluczami (CHG-9, EVP-4288, retryQueueEnabled). Przyciski: czasownik + obiekt
  (Send for approval, Resolve).
- Bez marketingu, wykrzykników i emoji.

## Ograniczenia

- Dostępność: WCAG 2.2 AA (kontrast 4,5:1 także dla szarych etykiet, ikony z etykietą, obsługa klawiaturą).
- Jasny motyw jako podstawowy.
- Przeglądarka na desktopie jako główne urządzenie; ekrany muszą działać też na tablecie i telefonie (menu się składa).
- Aplikacje mają różne stosy (Fastify + statyczny frontend, NestJS + React, Python); wspólny wygląd musi dać się
  wdrożyć bez wspólnej biblioteki komponentów, przez tokeny i opisane wzorce.

## Antywzorce

- Ciemne, „hakerskie” pulpity, neonowe gradienty, efekty dla efektu.
- Wygląd szablonu „AI SaaS”: lawendowe gradienty, świecące karty, emoji jako ikony.
- Różne powłoki i nawigacja w każdej aplikacji.
- Kolor jako jedyny nośnik stanu; szary tekst poniżej kontrastu AA.
