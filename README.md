# Pomiar

Zdjęcia z miarką, szkice i notatki → opis pomiaru w JSON → interaktywny model 3D, OBJ z materiałami do PRO100 i opcjonalnie arkusze A4.

**[Pobierz demonstracyjny HTML](https://github.com/Tomaszconiemasz/Pomiar/raw/refs/heads/main/examples/demo.html)** i otwórz go lokalnie w przeglądarce z WebGL. Przykład jest fikcyjny. Plik po pobraniu działa bez sieci.

## Uruchomienie

Pobierz lub sklonuj repozytorium. Zainstaluj [uv](https://docs.astral.sh/uv/getting-started/installation/) na Windows, macOS lub Linuksie. W terminalu w katalogu repozytorium wykonaj

```sh
uv run pomiar.py examples/demo.json --pdf
```

Przy pierwszym uruchomieniu uv pobiera potrzebne zależności oraz w razie potrzeby Pythona. Sam generator działa lokalnie i nie wymaga kluczy API. PDF wymaga czcionki Arial lub DejaVu Sans. Pomiń flagę `--pdf`, jeśli wystarczy model.

## Własny pomiar z AI

1. Utwórz prywatny katalog `input` i umieść tam zdjęcia, szkice, film lub notatki. Wybierz agenta, który może odczytywać Twoje formaty i uruchamiać polecenia. Sprawdź zasady przetwarzania danych wybranego dostawcy przed przekazaniem materiałów klientów.
2. Otwórz repozytorium w narzędziu AI. Wklej polecenie

> Przeczytaj AGENTS.md i WORKFLOW.md. Wykonaj pomiar z input, zapisz pomiar.json, wygeneruj HTML i PRO100. Przygotuj też PDF A4. Wypisz braki i miejsca do sprawdzenia.

3. Sprawdź raport i pomiary. Wprowadź korekty w JSON i powtórz eksport bez ponownego analizowania zdjęć.

Analizę zdjęć wykonuje wskazany przez Ciebie model. Skrypt sam nie rozpoznaje zdjęć. Dla modelu bez dostępu do plików załącz WORKFLOW.md, schema.json, examples/demo.json oraz potrzebne materiały. Odbierz JSON i uruchom generator lokalnie.

## Własny JSON bez AI

```sh
uv run pomiar.py pomiar.json --check
uv run pomiar.py pomiar.json -o output
```

Katalog wynikowy jest domyślnie nazwany `output`. Kolejne uruchomienie zastępuje pliki tego samego typu. Dla kolejnego mieszkania wybierz nowy katalog. Starszy PDF pozostanie, jeśli pominiesz flagę PDF.

- **Pomiar.html** zawiera model i wszystkie dane potrzebne do podglądu. Kliknij instalację, aby zobaczyć odległości od boków, podłogi i sufitu. Po otwarciu modelu miarka mierzy do najbliższego brzegu. W ustawieniach wybierz środek lub brzeg, zakres wymiarów i dodatkową krawędź odniesienia. Pomiar dotyczy elementów przypisanych do tej samej ściany.
- **Pomiar.obj i Pomiar.mtl** trzymaj razem. W PRO100 wybierz Plik → Import → Model 3D, otwórz OBJ, ustaw mm i rozdzielenie brył po materiale. Każda bryła otrzymuje własny materiał. Sprawdź skalę na znanym wymiarze. Podłoga jest tylko w HTML. W OBJ gotowa posadzka wypada na wysokości zero. Kolory są płaskie, a linie wymiarowe pozostają w HTML.
- **Pomiar.pdf** zawiera widoki ścian i tabele w mm na A4. Nie odczytuj wymiarów linijką z wydruku.

## Zdjęcia i kontrola pomiaru

Po wybraniu punktu w 3D lub w miarce kliknij **Foto**. Liczba w nawiasie oznacza liczbę zdjęć tego punktu. Bez zdjęć przycisk jest ukryty. Panel rozróżnia pomiary krawędzi i odległości obliczone do środka. Kliknij miniaturę, aby otworzyć zdjęcie, a następnie zdjęcie, aby zobaczyć pełny rozmiar. **Kontrola** pokazuje rozbieżności, profile i wymiary wymagające weryfikacji. Fikcyjne demo nie zawiera zdjęć.

**Galeria** zawiera po jednym egzemplarzu każdego dołączonego zdjęcia. Wyszukuj po podpisie, numerze lub nazwie punktu. Filtr **Bez przypisania** pokazuje zdjęcia niezwiązane z żadnym punktem. W widoku punktu **Foto** nadal otwiera tylko jego zdjęcia.

Prywatny HTML z multimediami utworzysz poleceniem `uv run pomiar.py pomiar.json --photos input/kopie -o output-prywatny`. Możesz użyć zdjęć z dowolnego telefonu lub aparatu w formacie JPEG, PNG, WebP, AVIF, HEIC lub HEIF. Generator zapisuje w HTML kopie AVIF w rozdzielczości wejściowej. Oryginały pozostają bez zmian. Zdjęcia nie wymagają danych o urządzeniu. Eksport obejmuje zdjęcia i klipy MP4 przypisane do punktów oraz dodatkowe zdjęcia wymienione w polu `gallery` projektu. Samodzielny HTML zawiera wszystkie załączniki, a do ich wyświetlenia potrzebna jest przeglądarka obsługująca AVIF. Zawartość można wydobyć z HTML. Nie udostępniaj pliku bez sprawdzenia. Szczegóły opisuje [procedura](WORKFLOW.md#5-dokumentacja-odczytów-i-kontrola-geometrii).

Model z teksturami i rendery z Blendera dołączysz opcją `--scena katalog`. Katalog zawiera `scena.json` oraz obrazy JPEG: tekstury, wypalone światło i rendery. W HTML pojawią się wtedy przyciski Rendery i Schemat. Pomiary nadal pochodzą z pliku JSON.

Scena obejmuje jedno pomieszczenie. Pola pliku `scena.json`:

| Pole | Zawartość |
|---|---|
| `version` | 1 |
| `light`, `lightMax` | obraz wypalonego światła i jasność odpowiadająca bieli |
| `textures` | nazwa tekstury i plik JPEG |
| `renders` | lista `file` i `caption` |
| `parts` | części modelu: `name`, `estimated`, `tex` albo `color` [R, G, B], `normal` [X, Z] do wnętrza dla części znikających razem ze ścianą, inaczej null |

Każda część ma też `pos`, `uv` i `light` (float32) oraz `index` (uint32), zapisane w base64, little-endian. Współrzędne są w mm, w układzie z WORKFLOW.md. Dla części bez tekstury lub bez wypalonego światła wpisz null w `uv` lub `light`.

Na telefonie jeden palec obraca model, a dwa palce powiększają go i przesuwają. Otwórz plik w przeglądarce, bo podgląd plików w telefonie może nie uruchomić modelu.

## Zakres i rozwój

Wersja 1 obsługuje prostokątne bryły, pionowe ściany równoległe do osi, prostokątne otwory i uskoki z kolejnych odcinków. Rury i łuki przedstawiaj jako obrysy. Generator sprawdza ciągłość zadeklarowanych obwodów i sumy podanych odcinków. Nie potwierdza poprawności odczytu zdjęć. Nierówności i kąty są opisane w raporcie, geometria pozostaje prostokątna. Zweryfikuj dane przed produkcją. Model jest przeznaczony do wnętrz mieszkalnych. Trzymaj początek układu blisko modelu.

- [Instrukcja dla AI i konwencja geometrii](WORKFLOW.md) oraz [schemat v1](schema.json)
- `model.py` waliduje i przelicza wymiary, `exporters.py` generuje pliki, `viewer/` zawiera interfejs. Dodając format wyjściowy, użyj wyniku build i dodaj opcję w pomiar.py. Zmiany niezgodne z formatem danych wymagają nowego numeru wersji i migracji.
- Testy uruchom poleceniem `uv run --with jsonschema --with reportlab --with pypdf --with "pillow>=11.3" --with "pillow-heif>=1" python -m unittest discover -s tests`. Po zmianie szablonu wygeneruj ponownie demonstracyjny HTML wyłącznie z demo.json.

Materiały robocze i wyniki są domyślnie ignorowane przez Git. Podgląd zawiera nazwy, notatki i geometrię. Nie umieszczaj tam danych identyfikujących klienta.

Licencja MIT. Dołączona biblioteka Three.js ma [własną licencję MIT](viewer/three.LICENSE).

## Narzędzia AI

Codex otrzymuje instrukcje w `AGENTS.md`, Claude Code w `CLAUDE.md`, Gemini CLI w `GEMINI.md`. W Antigravity lub innym narzędziu wskaż wprost `WORKFLOW.md` oraz schemat. Nie jest wymagana integracja z konkretnym dostawcą.
