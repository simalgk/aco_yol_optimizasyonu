import unittest

import numpy as np

from aco import run_aco


class TestAntColonyOptimization(unittest.TestCase):
    def setUp(self):
        # Asimetrik maliyet matrisi: A -> B ile B -> A aynı olmak zorunda değildir.
        self.cost = np.array(
            [
                [0, 4, 8, 7, 3],
                [5, 0, 2, 6, 4],
                [7, 3, 0, 2, 8],
                [4, 7, 5, 0, 3],
                [6, 4, 7, 5, 0],
            ],
            dtype=float,
        )

    def test_tour_visits_every_node_once_and_returns_to_start(self):
        tour, cost, history = run_aco(
            self.cost, n_ants=15, n_iter=30, seed=7, start_node=2
        )
        self.assertEqual(tour[0], 2)
        self.assertEqual(sorted(tour), list(range(len(self.cost))))
        self.assertAlmostEqual(
            cost,
            sum(
                self.cost[tour[i], tour[(i + 1) % len(tour)]]
                for i in range(len(tour))
            ),
        )
        self.assertEqual(len(history), 30)

    def test_same_seed_returns_same_result(self):
        first = run_aco(self.cost, n_ants=12, n_iter=20, seed=123)
        second = run_aco(self.cost, n_ants=12, n_iter=20, seed=123)
        self.assertEqual(first, second)

    def test_best_history_never_increases(self):
        _, _, history = run_aco(self.cost, n_ants=10, n_iter=25, seed=11)
        self.assertTrue(all(a >= b for a, b in zip(history, history[1:])))

    def test_non_square_matrix_is_rejected(self):
        with self.assertRaises(ValueError):
            run_aco(np.ones((3, 4)))

    def test_infinite_edge_is_rejected(self):
        bad = self.cost.copy()
        bad[0, 1] = np.inf
        with self.assertRaises(ValueError):
            run_aco(bad)

    def test_zero_off_diagonal_edge_is_rejected(self):
        bad = self.cost.copy()
        bad[0, 1] = 0
        with self.assertRaises(ValueError):
            run_aco(bad)

    def test_invalid_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            run_aco(self.cost, rho=1.0)
        with self.assertRaises(ValueError):
            run_aco(self.cost, start_node=99)
        with self.assertRaises(ValueError):
            run_aco(self.cost, alpha=float("nan"))


if __name__ == "__main__":
    unittest.main()
