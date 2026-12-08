from pathlib import Path

from zensvi.cv import Segmenter

BASE_DIR = Path(__file__).resolve().parent.parent  # script mudou de raiz para src/ em 14/10/2026
IMAGE_PATH = BASE_DIR / "outputs" / "gsv_teste" / "superquadra_sqs308_A.jpg"
OUTPUT_DIR = BASE_DIR / "outputs" / "segmentacao_teste"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    segmenter = Segmenter(dataset="cityscapes", task="semantic", device="cpu")
    segmenter.segment(
        dir_input=str(IMAGE_PATH),
        dir_image_output=str(OUTPUT_DIR),
        dir_summary_output=str(OUTPUT_DIR),
        save_image_options="segmented_image blend_image",
        save_format="csv",
    )
    print(f"Segmentacao salva em: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
