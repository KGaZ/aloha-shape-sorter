# Sorter kształtów: ACT na ALOHA

Projekt z przedmiotu AI w robotyce (UAM, 2026). Lewe ramię robota ALOHA 2 w symulacji MuJoCo wkłada losowy klocek (koło, kwadrat, prostokąt) do pasującego otworu z luzem 3,5 mm. Polityka to ACT trenowany w LeRobot 0.6.1.

## Uruchomienie od zera

macOS (Apple Silicon) i Linux:

```bash
curl -LsSf https://raw.githubusercontent.com/KGaZ/aloha-shape-sorter/main/install.sh | bash
```

Windows (PowerShell, karta NVIDIA):

```powershell
irm https://raw.githubusercontent.com/KGaZ/aloha-shape-sorter/main/install.ps1 | iex
```

Skrypt instaluje [uv](https://docs.astral.sh/uv/) (jeśli go nie ma), pobiera repozytorium do `~/aloha-shape-sorter`, instaluje zależności i otwiera menu. Pierwsze uruchomienie trwa kilka minut.

Później wystarczy w katalogu projektu:

```bash
uv run python -m sorter_sim.menu
```

albo dwuklik na `start.command` (macOS) lub `start.bat` (Windows).

## Menu

Menu pokazuje modele i to, czy są już pobrane. Wybrany model pobiera się z Hugging Face (ok. 200 MB), a potem można go uruchomić zwykle albo z temporal ensembling (Lens), z podglądem 3D albo bez.

| Model | Opis | Wynik |
|---|---|---|
| [Luna 1.0](https://huggingface.co/Jakgal9/Luna-1.0) | pierwszy działający model | 53% |
| [Vega 2.0](https://huggingface.co/Jakgal9/Vega-2.0) | więcej danych, dłuższy trening | 60% |
| [Vega 2.5](https://huggingface.co/Jakgal9/Vega-2.5) | najlepszy checkpoint v2 | 73% |
| [Ikar 2.6](https://huggingface.co/Jakgal9/Ikar-2.6) | przykład przeuczenia | 65% |
| [Polaris 3.0](https://huggingface.co/Jakgal9/Polaris-3.0) | ekspert ze sprzężeniem zwrotnym, DART, 224 px | 92% (Lens 96%) |
| [Polaris 3.5](https://huggingface.co/Jakgal9/Polaris-3.5) | Polaris 3.0 trenowany dalej (150k kroków), model końcowy | 96% |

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
