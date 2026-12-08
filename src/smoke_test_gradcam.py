from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.image import show_cam_on_image
from pytorch_grad_cam.utils.model_targets import RawScoresOutputTarget

from zensvi.cv import ClassifierPerception
from zensvi.cv.classification.perception import ImageDataset

BASE_DIR = Path(__file__).resolve().parent.parent  # script mudou de raiz para src/ em 14/10/2026
IMAGENS = {
    "sqs308_menos_verde": BASE_DIR / "outputs" / "gsv_teste" / "superquadra_sqs308_A.jpg",
    "sqs308_mais_verde": BASE_DIR / "outputs" / "gsv_extremos" / "sqs308_int_h180.jpg",
}
OUTPUT_DIR = BASE_DIR / "outputs" / "gradcam_teste"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DIMENSOES = ["safer", "more depressing"]


def carregar_tensor(image_path: Path) -> torch.Tensor:
    dataset = ImageDataset([image_path])
    _, tensor = dataset[0]
    return tensor.unsqueeze(0)


def imagem_para_float01(image_path: Path) -> np.ndarray:
    img = Image.open(image_path).convert("RGB").resize((224, 224))
    return np.array(img).astype(np.float32) / 255.0


def main():
    resultados = []
    for rotulo, caminho in IMAGENS.items():
        input_tensor = None
        rgb_float = None

        for dimensao in DIMENSOES:
            nome_saida = OUTPUT_DIR / f"{rotulo}_{dimensao.replace(' ', '_')}.jpg"

            if nome_saida.exists():
                print(f"[JA EXISTE] {nome_saida.name} -- pulando recalculo")
                continue

            if input_tensor is None:
                input_tensor = carregar_tensor(caminho)
                rgb_float = imagem_para_float01(caminho)

            classifier = ClassifierPerception(perception_study=dimensao, device="cpu")
            modelo = classifier.model

            with torch.no_grad():
                score = modelo(input_tensor).item()

            cam = GradCAM(model=modelo, target_layers=[modelo.resnet50.layer4[-1]])
            grayscale_cam = cam(input_tensor=input_tensor, targets=[RawScoresOutputTarget()])[0]
            visualizacao = show_cam_on_image(rgb_float, grayscale_cam, use_rgb=True)
            cv2.imwrite(str(nome_saida), cv2.cvtColor(visualizacao, cv2.COLOR_RGB2BGR))

            resultados.append((rotulo, dimensao, score))
            print(f"{rotulo} | {dimensao}: score={score:.3f} -> {nome_saida.name}")

    if resultados:
        print("\n--- Resumo (apenas o que foi recalculado nesta execucao) ---")
        for rotulo, dimensao, score in resultados:
            print(f"{rotulo:20s} {dimensao:18s} {score:.3f}")


if __name__ == "__main__":
    main()
