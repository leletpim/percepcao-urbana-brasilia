import math

import numpy as np
from statsmodels.stats.power import FTestAnovaPower, TTestIndPower

K_ZONAS = 4          # eixo monumental, escala gregaria, interior de superquadra, W3
ALPHA = 0.05
POWER_ALVO = 0.80
ARE_KW_VS_ANOVA = 3 / math.pi  # ~0.955

EFEITOS_COHEN = {
    "pequeno": 0.10,
    "medio": 0.25,
    "grande": 0.40,
}

N_PLANO_TOTAL = (500, 750)  # faixa ja definida no plano de pesquisa (secao 2.4)
N_AMOSTRA_TOTAL = 599       # amostra final (Eixo com 149: ponto 125 excluido, tunel sob a Rodoviaria)


def n_necessario_kruskal_wallis(effect_size_f: float, k: int = K_ZONAS,
                                  alpha: float = ALPHA, power: float = POWER_ALVO) -> tuple[int, int]:
    """Retorna (n_por_grupo, n_total) necessarios para o Kruskal-Wallis detectar o efeito dado, com o poder e alpha especificados."""
    analysis = FTestAnovaPower()
    n_total_anova = analysis.solve_power(effect_size=effect_size_f, alpha=alpha, power=power, k_groups=k)
    n_total_kw = math.ceil(n_total_anova / ARE_KW_VS_ANOVA)
    return math.ceil(n_total_kw / k), n_total_kw


def efeito_minimo_detectavel(n_total: int, k: int = K_ZONAS, alpha: float = ALPHA,
                             power: float = POWER_ALVO) -> float:
    """Menor f de Cohen que o Kruskal-Wallis detecta com n_total pontos."""
    return FTestAnovaPower().solve_power(nobs=n_total * ARE_KW_VS_ANOVA, alpha=alpha, power=power, k_groups=k)


def d_minimo_dunn(n_por_zona: int, k: int = K_ZONAS, alpha: float = ALPHA, power: float = POWER_ALVO) -> float:
    """Menor d de Cohen detectavel numa comparacao par-a-par entre duas zonas (post-hoc de Dunn), com correcao de Bonferroni para as k(k-1)/2 comparacoes."""
    n_comparacoes = k * (k - 1) // 2
    d = TTestIndPower().solve_power(nobs1=n_por_zona * ARE_KW_VS_ANOVA, alpha=alpha / n_comparacoes,
                                    power=power, ratio=1)
    return abs(float(np.ravel(d)[0]))  # solve_power devolve array de 1 elemento, as vezes a raiz negativa


def main():
    print(f"Parametros: k={K_ZONAS} zonas, alpha={ALPHA}, poder-alvo={POWER_ALVO}, "
          f"ARE(KW vs ANOVA)={ARE_KW_VS_ANOVA:.3f}\n")
    print(f"{'Efeito (Cohen 1988)':25s} {'f':>6s}  {'n/zona':>8s}  {'N total':>8s}")

    resultados = {}
    for nome, f in EFEITOS_COHEN.items():
        n_zona, n_total = n_necessario_kruskal_wallis(f)
        resultados[nome] = (n_zona, n_total)
        print(f"{nome:25s} {f:>6.2f}  {n_zona:>8d}  {n_total:>8d}")

    print(f"\nAmostra final: {N_AMOSTRA_TOTAL} pontos (~{N_AMOSTRA_TOTAL // K_ZONAS}/zona; "
          "a unidade de analise e' o ponto, nao a imagem)")
    print(f"-> Kruskal-Wallis detecta efeitos a partir de f = {efeito_minimo_detectavel(N_AMOSTRA_TOTAL):.2f} "
          f"com {int(POWER_ALVO*100)}% de poder (efeito medio exige {resultados['medio'][1]} pontos).")
    print(f"-> Dunn (2 zonas, Bonferroni) detecta diferencas a partir de "
          f"d = {d_minimo_dunn(N_AMOSTRA_TOTAL // K_ZONAS):.2f} (efeito medio: d = 0,50).")
    print("-> Detectar efeito PEQUENO exigiria uma amostra impraticável para um TCC "
          f"({resultados['pequeno'][1]} pontos no total).")


if __name__ == "__main__":
    main()
