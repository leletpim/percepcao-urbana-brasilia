from pathlib import Path

import numpy as np
import torch
from PIL import Image
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.model_targets import RawScoresOutputTarget
from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation

from zensvi.cv import ClassifierPerception
from zensvi.cv.classification.perception import ImageDataset

BASE_DIR = Path(__file__).resolve().parent.parent
IMAGEM = BASE_DIR / "outputs" / "gsv_teste" / "superquadra_sqs308_A.jpg"  # ver docs/README do outputs/gsv_teste
DIMENSOES = ["safer", "more depressing"]
TAMANHO = 224  # mesma resolucao usada pelo ImageDataset do zensvi

MODELO_SEG = "facebook/mask2former-swin-tiny-cityscapes-semantic"


def carregar_tensor_classificador(image_path: Path) -> torch.Tensor:
    dataset = ImageDataset([image_path])
    _, tensor = dataset[0]
    return tensor.unsqueeze(0)


def obter_cam_bruto(image_path: Path, dimensao: str) -> tuple[np.ndarray, float]:
    input_tensor = carregar_tensor_classificador(image_path)
    classifier = ClassifierPerception(perception_study=dimensao, device="cpu")
    modelo = classifier.model

    with torch.no_grad():
        score = modelo(input_tensor).item()

    cam = GradCAM(model=modelo, target_layers=[modelo.resnet50.layer4[-1]])
    grayscale_cam = cam(input_tensor=input_tensor, targets=[RawScoresOutputTarget()])[0]
    return grayscale_cam, score  # shape (224, 224), valores em [0, 1]


def obter_mapa_segmentacao(image_path: Path) -> tuple[np.ndarray, dict]:
    processor = AutoImageProcessor.from_pretrained(MODELO_SEG)
    modelo = Mask2FormerForUniversalSegmentation.from_pretrained(MODELO_SEG)
    modelo.eval()

    imagem = Image.open(image_path).convert("RGB")
    inputs = processor(images=imagem, return_tensors="pt")
    with torch.no_grad():
        outputs = modelo(**inputs)

    # redimensiona a predicao para bater pixel-a-pixel com o CAM (224x224)
    mapa = processor.post_process_semantic_segmentation(
        outputs, target_sizes=[(TAMANHO, TAMANHO)]
    )[0].numpy()

    id2label = modelo.config.id2label
    return mapa, id2label


def calcular_metricas(cam: np.ndarray, mapa_seg: np.ndarray, id2label: dict) -> list[dict]:
    total_pixels = mapa_seg.size
    soma_cam_total = cam.sum()

    resultados = []
    for classe_id in np.unique(mapa_seg):
        mascara = mapa_seg == classe_id
        fracao_area = mascara.sum() / total_pixels
        fracao_energia = cam[mascara].sum() / soma_cam_total if soma_cam_total > 0 else 0.0
        razao = (fracao_energia / fracao_area) if fracao_area > 0 else float("nan")
        resultados.append({
            "classe": id2label.get(int(classe_id), f"id_{classe_id}"),
            "fracao_area": fracao_area,
            "fracao_energia_cam": fracao_energia,
            "razao_concentracao": razao,
        })
    resultados.sort(key=lambda r: -r["fracao_energia_cam"])
    return resultados


def main():
    print(f"Imagem: {IMAGEM.name}\n")
    mapa_seg, id2label = obter_mapa_segmentacao(IMAGEM)
    print(f"Classes presentes na imagem: {sorted(set(id2label.get(int(c), str(c)) for c in np.unique(mapa_seg)))}\n")

    for dimensao in DIMENSOES:
        cam, score = obter_cam_bruto(IMAGEM, dimensao)
        metricas = calcular_metricas(cam, mapa_seg, id2label)

        print(f"--- {dimensao} (score={score:.3f}) ---")
        print(f"{'Classe':15s} {'% da área':>10s} {'% da energia CAM':>18s} {'Razão conc.':>12s}")
        for m in metricas:
            print(f"{m['classe']:15s} {m['fracao_area']*100:>9.1f}% {m['fracao_energia_cam']*100:>17.1f}% "
                  f"{m['razao_concentracao']:>12.2f}")
        print()


if __name__ == "__main__":
    main()
