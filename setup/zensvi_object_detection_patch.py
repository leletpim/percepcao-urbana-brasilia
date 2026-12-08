import re
import zensvi.cv

path = zensvi.cv.__file__

with open(path, "r", encoding="utf-8") as f:
    content = f.read()

old = "from .object_detection import ObjectDetector\nfrom .segmentation import Segmenter"
new = (
    "from .segmentation import Segmenter\n\n"
    "try:\n"
    "    from .object_detection import ObjectDetector\n"
    "except ImportError:\n"
    "    ObjectDetector = None"
)

if old in content:
    content = content.replace(old, new)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Patch aplicado em {path}")
elif "except ImportError:\n    ObjectDetector = None" in content:
    print("Patch ja estava aplicado, nada a fazer.")
else:
    print("AVISO: padrao esperado nao encontrado — verifique manualmente:", path)
