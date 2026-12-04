"""Ant Colony Optimization (ACO) ile kapalı gezgin satıcı problemi çözümü."""

from __future__ import annotations

import math
from numbers import Integral
from typing import Optional

import numpy as np


def _validate_cost_matrix(cost: np.ndarray) -> np.ndarray:
    """Maliyet matrisini doğrular; yönlü (asimetrik) maliyetleri destekler."""
    matrix = np.asarray(cost, dtype=float)

    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise ValueError("Maliyet matrisi kare (n x n) boyutunda olmalıdır.")
    if matrix.shape[0] < 3:
        raise ValueError("ACO için en az 3 konum gereklidir.")
    if not np.all(np.isfinite(matrix)):
        raise ValueError(
            "Maliyet matrisinde eksik veya sonsuz değer var. Tüm konum çiftleri için "
            "geçerli Google Maps sürüş verisi alınmalıdır."
        )
    if np.any(matrix < 0):
        raise ValueError("Maliyetler negatif olamaz.")
    off_diagonal = matrix[~np.eye(matrix.shape[0], dtype=bool)]
    if np.any(off_diagonal <= 0):
        raise ValueError("Farklı konumlar arasındaki maliyetler sıfırdan büyük olmalıdır.")
    if not np.allclose(np.diag(matrix), 0.0):
        raise ValueError("Maliyet matrisinin köşegenindeki (i, i) değerleri 0 olmalıdır.")

    return matrix


def run_aco(
    dist: np.ndarray,
    n_ants: int = 30,
    n_iter: int = 150,
    alpha: float = 1.0,
    beta: float = 3.0,
    rho: float = 0.5,
    q: float = 100.0,
    seed: Optional[int] = 42,
    start_node: int = 0,
) -> tuple[list[int], float, list[float]]:
    """Sabit bir başlangıç konumundan başlayan kapalı turu ACO ile arar.

    ``dist`` isimli parametre, mesafe veya süre maliyet matrisi olabilir. Matrisin
    simetrik olması beklenmez; A → B ve B → A değerleri ayrı ayrı kullanılır.

    Dönüş:
        En iyi tur (başlangıç düğümü listenin sonunda tekrarlanmaz), en iyi maliyet
        ve her iterasyondaki şimdiye kadarki en iyi maliyet listesi.
    """
    matrix = _validate_cost_matrix(dist)
    n = matrix.shape[0]

    if not isinstance(n_ants, Integral) or isinstance(n_ants, bool) or n_ants < 1:
        raise ValueError("Karınca sayısı en az 1 olan bir tam sayı olmalıdır.")
    if not isinstance(n_iter, Integral) or isinstance(n_iter, bool) or n_iter < 1:
        raise ValueError("İterasyon sayısı en az 1 olan bir tam sayı olmalıdır.")

    numeric_parameters = {"alpha": alpha, "beta": beta, "rho": rho, "Q": q}
    for parameter_name, parameter_value in numeric_parameters.items():
        try:
            finite = math.isfinite(float(parameter_value))
        except (TypeError, ValueError):
            finite = False
        if not finite:
            raise ValueError(f"{parameter_name} sonlu bir sayı olmalıdır.")

    alpha = float(alpha)
    beta = float(beta)
    rho = float(rho)
    q = float(q)
    if alpha < 0 or beta < 0:
        raise ValueError("Alpha ve beta negatif olamaz.")
    if not 0 < rho < 1:
        raise ValueError("Buharlaşma oranı 0 ile 1 arasında olmalıdır.")
    if q <= 0:
        raise ValueError("Feromon sabiti Q sıfırdan büyük olmalıdır.")
    if not isinstance(start_node, Integral) or isinstance(start_node, bool):
        raise ValueError("Başlangıç indeksi tam sayı olmalıdır.")
    if not 0 <= start_node < n:
        raise ValueError(f"Başlangıç indeksi 0 ile {n - 1} arasında olmalıdır.")

    rng = np.random.default_rng(seed)
    pheromone = np.ones((n, n), dtype=float)
    np.fill_diagonal(pheromone, 0.0)

    # Sezgisel bilgi: maliyeti düşük kenarlar daha çekicidir.
    heuristic = 1.0 / np.maximum(matrix, 1e-12)
    np.fill_diagonal(heuristic, 0.0)

    best_tour: Optional[list[int]] = None
    best_cost = float("inf")
    history: list[float] = []
    all_nodes = np.arange(n)

    for _ in range(int(n_iter)):
        iteration_tours: list[list[int]] = []
        iteration_costs: list[float] = []

        for _ant in range(int(n_ants)):
            tour = [int(start_node)]
            unvisited = set(all_nodes.tolist())
            unvisited.remove(int(start_node))

            while unvisited:
                current = tour[-1]
                candidates = np.array(sorted(unvisited), dtype=int)

                # Log uzayındaki hesaplama, yüksek alpha/beta değerlerinde taşmayı azaltır.
                log_weights = (
                    float(alpha) * np.log(np.maximum(pheromone[current, candidates], 1e-300))
                    + float(beta) * np.log(np.maximum(heuristic[current, candidates], 1e-300))
                )
                log_weights -= np.max(log_weights)
                weights = np.exp(log_weights)
                weight_sum = float(weights.sum())
                if not np.isfinite(weight_sum) or weight_sum <= 0:
                    probabilities = np.full(len(candidates), 1.0 / len(candidates))
                else:
                    probabilities = weights / weight_sum

                next_node = int(rng.choice(candidates, p=probabilities))
                tour.append(next_node)
                unvisited.remove(next_node)

            # Son düğümden başlangıca dönüş kenarı da toplam maliyete dahildir.
            tour_cost = float(
                sum(matrix[tour[i], tour[(i + 1) % n]] for i in range(n))
            )
            iteration_tours.append(tour)
            iteration_costs.append(tour_cost)

            if tour_cost < best_cost:
                best_cost = tour_cost
                best_tour = tour.copy()

        # Feromon buharlaşması.
        pheromone *= 1.0 - float(rho)
        np.fill_diagonal(pheromone, 0.0)

        # Yalnızca kullanılan yön için feromon bırakılır: matris yönlü olabilir.
        for tour, tour_cost in zip(iteration_tours, iteration_costs):
            deposit = float(q) / max(tour_cost, 1e-12)
            for index in range(n):
                current = tour[index]
                next_node = tour[(index + 1) % n]
                pheromone[current, next_node] += deposit

        history.append(best_cost)

    if best_tour is None:  # Savunmacı kontrol; normal akışta buraya gelinmez.
        raise RuntimeError("ACO geçerli bir tur oluşturamadı.")

    return best_tour, best_cost, history
