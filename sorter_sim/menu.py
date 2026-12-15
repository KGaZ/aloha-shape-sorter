import os
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELE = ROOT / "modele"
HF_USER = "Jakgal9"
SCENY = ROOT / "assets/menagerie/aloha"
ZMIERZONE = (1, 2, 3.5, 5, 6.5, 10)

MODELS = [
    ("Luna 1.0", "Luna-1.0", "act-aloha-sorter/checkpoints/040000", "53%"),
    ("Vega 2.0", "Vega-2.0", "act-aloha-sorter-v2/checkpoints/100000", "60%"),
    ("Vega 2.5", "Vega-2.5", "act-aloha-sorter-v2/checkpoints/150000", "73%"),
    ("Ikar 2.6", "Ikar-2.6", "act-aloha-sorter-v2/checkpoints/200000", "65%"),
    ("Polaris 3.0", "Polaris-3.0", "act-aloha-sorter-v3/checkpoints/100000", "92%"),
    ("Polaris 3.5", "Polaris-3.5", "act-aloha-sorter-v3/checkpoints/150000", "96%"),
]


def lokalnie(repo, run):
    p = ROOT / "outputs/train" / run / "pretrained_model"
    if (p / "model.safetensors").exists():
        return p
    p = MODELE / repo
    if (p / "model.safetensors").exists():
        return p
    return None


def pobierz(repo):
    from huggingface_hub import snapshot_download

    print(f"pobieranie {HF_USER}/{repo} (ok. 200 MB)...")
    snapshot_download(f"{HF_USER}/{repo}", local_dir=MODELE / repo)
    return MODELE / repo


def pytanie(txt, domyslnie):
    a = input(f"{txt} [{domyslnie}]: ").strip()
    return a or domyslnie


def liczba(txt, domyslnie, od, do, krok=1):
    while True:
        a = pytanie(f"{txt} ({od}-{do})", domyslnie).replace(",", ".")
        try:
            x = float(a)
        except ValueError:
            x = None
        if x is not None and od <= x <= do and x % krok == 0:
            return x
        print(f"podaj liczbe od {od} do {do}, co {krok}")


def scena(luz):
    if luz == 3.5:
        return "sorter.xml"
    plik = f"sorter_luz{luz}.xml"
    env = dict(os.environ, LUZ=str(luz / 1000), ROW="0.001" if luz in ZMIERZONE else "0.0005")
    subprocess.run([sys.executable, "-m", "sorter_sim.gen_scene", str(SCENY / plik)], cwd=ROOT, env=env, check=True, stdout=subprocess.DEVNULL)
    return plik


def tabelka():
    print()
    print("Sorter ksztaltow - ACT na ALOHA")
    print()
    print(f"  {'nr':3s} {'model':13s} {'wynik':6s} lokalnie")
    for i, (nazwa, repo, run, wynik) in enumerate(MODELS, 1):
        print(f"  {i:<3d} {nazwa:13s} {wynik:6s} {'tak' if lokalnie(repo, run) else 'nie'}")
    print()
    print("  wynik = skutecznosc na 3,5 mm luzu (60-90 prob)")
    print()


def python_do_podgladu():
    if sys.platform != "darwin":
        return sys.executable
    mj = Path(sys.executable).with_name("mjpython")
    return str(mj) if mj.exists() else None


def uruchom(ckpt, plik, co_ile, n, podglad):
    exe = sys.executable
    if podglad:
        exe = python_do_podgladu()
        if exe is None:
            print("brak mjpython, odpalam bez podgladu")
            exe, podglad = sys.executable, False
    seed = random.randint(0, 99999)
    cmd = [exe, "-m", "sorter_sim.eval", str(ckpt), "-n", str(n), "--seed", str(seed), "--scene", plik]
    if podglad:
        cmd.append("--show")
    if co_ile:
        cmd += ["--ensemble", "0.01", "--co-ile", str(co_ile)]
    print(f"seed {seed}")
    env = dict(os.environ, PYTORCH_ENABLE_MPS_FALLBACK="1")
    subprocess.run(cmd, cwd=ROOT, env=env)


def main():
    while True:
        tabelka()
        a = input("wybierz model (q - wyjscie): ").strip().lower()
        if a in ("q", "exit", ""):
            return
        if not a.isdigit() or not 1 <= int(a) <= len(MODELS):
            print("nie ma takiego numeru")
            continue
        nazwa, repo, run, _ = MODELS[int(a) - 1]
        ckpt = lokalnie(repo, run)
        if ckpt is None:
            if pytanie(f"{nazwa} nie jest pobrany, pobrac z Hugging Face? t/n", "t").lower() != "t":
                continue
            ckpt = pobierz(repo)
        lens = pytanie("tryb: 1 zwykly, 2 Lens (temporal ensembling)", "1") == "2"
        co_ile = int(liczba("co ile klatek odpalac model, 1 = w kazdej", "1", 1, 100)) if lens else 0
        luz = liczba("luz otworu w mm, trening byl na 3.5", "3.5", 1, 12, 0.5)
        n = int(liczba("ile prob", "15", 1, 1000))
        podglad = pytanie("podglad 3D? t/n", "t").lower() == "t"
        tryb = f" Lens co {co_ile} kl." if lens else ""
        print(f"\n{nazwa}{tryb}, luz {luz:g} mm, {n} prob\n")
        uruchom(ckpt, scena(luz), co_ile, n, podglad)
        input("\nenter - powrot do menu")


if __name__ == "__main__":
    main()
