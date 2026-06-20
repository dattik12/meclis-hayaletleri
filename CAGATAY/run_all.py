"""
TEK KOMUTLA HER ŞEYİ ÇALIŞTIR.

Adım 1: Mock data üret
Adım 2: Pipeline'ı çalıştır (Spark varsa onu, yoksa pandas ile)
Adım 3: Çıktıları BÜLENT klasörüne kopyala (dashboard'da hemen test edebilsin)

Kullanım:
  python run_all.py              (Spark varsa onu kullanır)
  python run_all.py --pandas     (Spark yoksa pandas ile çalışır)
"""

import sys
import subprocess
import shutil
from pathlib import Path

USE_PANDAS = "--pandas" in sys.argv
PYTHON = sys.executable
BASE = Path(__file__).parent
BULENT_DIR = BASE.parent / "BULENT"

print("=" * 60)
print("MECLİS HAYALETLERİ — Full Pipeline")
print(f"Mod: {'PANDAS (Spark yok)' if USE_PANDAS else 'SPARK'}")
print("=" * 60)

# Adım 1: Mock data
print("\n[1/3] Mock data üretiliyor...")
r = subprocess.run([PYTHON, "src/generate_mock_data.py"], cwd=BASE, capture_output=True, text=True)
print(r.stdout)
if r.returncode != 0:
    print("HATA:", r.stderr[-500:])
    sys.exit(1)

# Adım 2: Pipeline
print("\n[2/3] Pipeline çalıştırılıyor...")
if USE_PANDAS:
    r = subprocess.run([PYTHON, "src/test_with_pandas.py"], cwd=BASE, capture_output=True, text=True)
else:
    r = subprocess.run([PYTHON, "src/pipeline.py"], cwd=BASE, capture_output=True, text=True)

print(r.stdout[-3000:])  # son 3000 karakter
if r.returncode != 0:
    print("HATA:", r.stderr[-500:])
    print("\nSpark yüklü değilse şunu dene: python run_all.py --pandas")
    sys.exit(1)

# Adım 3: NLP analizi
print("\n[3/4] NLP analizi çalıştırılıyor...")
r = subprocess.run([PYTHON, "src/nlp_analysis.py"], cwd=BASE, capture_output=True, text=True)
print(r.stdout[-2000:])
if r.returncode != 0:
    print("NLP HATA (devam ediliyor):", r.stderr[-300:])

# Adım 4: Bülent klasörüne kopyala
print("\n[4/4] Çıktılar Bülent klasörüne kopyalanıyor...")
for f in ["vekil_skorlari.csv", "tum_bulgular.json", "nlp_bulgular.json"]:
    src = BASE / "data" / "processed" / f
    dst = BULENT_DIR / f
    if src.exists():
        shutil.copy(src, dst)
        print(f"  ✓ {f} → {dst}")

print("\n" + "=" * 60)
print("HER ŞEY TAMAM!")
print("=" * 60)
print(f"  Çıktılar: {BASE / 'data' / 'processed'}")
print(f"  Bülent klasörü: {BULENT_DIR}")
print("\nBülent'in yapması gereken:")
print("  1. cd BULENT")
print("  2. pip install -r requirements.txt")
print("  3. streamlit run src/app.py")
print("\nNLP çıktısı: data/processed/nlp_bulgular.json")
print("  → Bülent'e söyle: nlp_bulgular.json'ı dashboard'a 'NLP Analizi' sayfası olarak eklesin")
