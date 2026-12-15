# Sorter kształtów: ACT na ALOHA

Projekt z przedmiotu AI w robotyce (UAM, 2026). Lewe ramię robota ALOHA 2 w symulacji MuJoCo wkłada losowy klocek (koło, kwadrat, prostokąt) do pasującego otworu z luzem 3,5 mm. Polityka to ACT trenowany w LeRobot 0.6.1.

## Uruchomienie

Są dwa sposoby, oba kończą się tym samym menu. Pierwsze uruchomienie pobiera kilka GB bibliotek, więc chwilę trwa. Na Windowsie potrzebna jest karta NVIDIA.

**1. Sam plik startowy.** Pobierz [start.bat](https://github.com/KGaZ/aloha-shape-sorter/blob/main/start.bat) (przycisk „Download raw file”) i kliknij go dwa razy. Plik pobierze resztę projektu do `aloha-shape-sorter` w katalogu domowym i otworzy menu.

Na macOS (Apple Silicon) i Linuksie to samo robi polecenie:

```bash
curl -LsSf https://raw.githubusercontent.com/KGaZ/aloha-shape-sorter/main/install.sh | bash
```

**2. Git clone.**

```bash
git clone https://github.com/KGaZ/aloha-shape-sorter
```

Potem w pobranym folderze uruchom `start.bat` (Windows) albo `start.command` (macOS).

W obu przypadkach skrypt sam instaluje [uv](https://docs.astral.sh/uv/), jeśli go nie ma, i potrzebne biblioteki. Menu można też otworzyć ręcznie:

```bash
uv run python -m sorter_sim.menu
```

## Menu

Menu pokazuje modele i to, czy są już pobrane. Wybrany model pobiera się z Hugging Face (ok. 200 MB), a potem można go uruchomić zwykle albo z temporal ensembling (Lens), z podglądem 3D albo bez.

Menu pyta też o:

- luz otworu: od 1 do 12 mm co 0,5 mm (domyślnie 3,5), scena generuje się sama,
- w trybie Lens: co ile klatek uruchamiać model (domyślnie w każdej, najwyżej co 100). Rzadziej znaczy mniej obliczeń i mniej planów do uśredniania. W `eval.py` to opcja `--co-ile`.

| Model | Opis | Wynik |
|---|---|---|
| [Luna 1.0](https://huggingface.co/Jakgal9/Luna-1.0) | pierwszy działający model | 53% |
| [Vega 2.0](https://huggingface.co/Jakgal9/Vega-2.0) | więcej danych, dłuższy trening | 60% |
| [Vega 2.5](https://huggingface.co/Jakgal9/Vega-2.5) | najlepszy checkpoint v2 | 73% |
| [Ikar 2.6](https://huggingface.co/Jakgal9/Ikar-2.6) | przykład przeuczenia | 65% |
| [Polaris 3.0](https://huggingface.co/Jakgal9/Polaris-3.0) | ekspert ze sprzężeniem zwrotnym, DART, 224 px | 92% (Lens 96%) |
| [Polaris 3.5](https://huggingface.co/Jakgal9/Polaris-3.5) | Polaris 3.0 trenowany dalej (150k kroków), model końcowy | 96% (Lens 98%) |

## Skuteczność a luz otworu

Modele trenowane na luzie 3,5 mm (Luna na starszej scenie z luzem 2,5-4 mm), sprawdzone na otworach od 1 do 10 mm. Luz to szczelina z każdej strony klocka. Każde pole to 60 prób, zapis: zwykły / Lens.

| Model | 1 mm | 2 mm | 3,5 mm | 5 mm | 6,5 mm | 10 mm |
|---|---|---|---|---|---|---|
| Ekspert | 63% | 100% | 100% | 100% | 100% | 100% |
| Luna 1.0 | 7 / 5% | 20 / 32% | 53 / 62% | 63 / 73% | 83 / 85% | 97 / 98% |
| Vega 2.0 | 18 / 25% | 43 / 52% | 60 / 70% | 78 / 77% | 87 / 92% | 97 / 92% |
| Vega 2.5 | 27 / 27% | 52 / 62% | 73 / 70% | 82 / 80% | 85 / 87% | 88 / 92% |
| Polaris 3.0 | 22 / 45% | 68 / 77% | 90 / 93% | 100 / 100% | 100 / 100% | 100 / 100% |
| Polaris 3.5 | 43 / 42% | 58 / 87% | 98 / 98% | 100 / 98% | 100 / 98% | 100 / 100% |

- Lens pomaga przy małym luzie: przy 2 mm łącznie z 48% na 62%, dla Polarisa 3.5 z 58% na 87%. Od 3,5 mm nie widać istotnej różnicy.
- Polaris od 5 mm ma 98-100%.
- Przy 1 mm nawet ekspert ma 63%.
- Sukces to klocek w pudełku. Od ok. 4 mm może wpaść też do złego otworu, więc wyniki od 5 mm mogą być zawyżone.
- Pojedynczy wynik z 60 prób ma niepewność do ok. ±12 punktów procentowych.

Wyniki Polarisa w tabeli modeli wyżej są z 90 prób (trzy ziarna), tutaj z 60 (dwa ziarna), stąd drobne różnice przy 3,5 mm.

Scenę z innym luzem (w metrach) generuje `gen_scene.py`, np. w bashu:

```bash
LUZ=0.002 uv run python sorter_sim/gen_scene.py assets/menagerie/aloha/sorter_luz2.0.xml
uv run python -m sorter_sim.eval modele/Polaris-3.5 -n 30 --seed 1000 --scene sorter_luz2.0.xml --ensemble 0.01
```

## Struktura

- `sorter_sim/robot.py`: robot ALOHA w MuJoCo jako robot LeRobot
- `sorter_sim/expert.py`: ekspert skryptowy (IK, korekta położenia przy opuszczaniu)
- `sorter_sim/record_auto.py`: nagrywanie zbioru, opcjonalnie z szumem (`--szum`)
- `sorter_sim/train.py`: trening (`lerobot-train`)
- `sorter_sim/eval.py`: ewaluacja polityki
- `sorter_sim/gen_scene.py`: generowanie sceny z otworami
- `sorter_sim/menu.py`: menu do uruchamiania modeli
- `assets/menagerie/aloha`: model ALOHA z [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie) (licencja w `assets/menagerie/aloha/LICENSE`) i nasze sceny `sorter.xml`, `sorter_wide.xml`

Na macOS podgląd 3D działa przez `mjpython` z pakietu mujoco. Menu wybiera go samo.
