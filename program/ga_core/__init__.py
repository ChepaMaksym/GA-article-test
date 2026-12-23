"""Shared genetic algorithm for the knapsack problem."""
from .controllers import Controller, parameter_controller, tournament_controller
from .engine import run_search
from .operators import make_rngs as create_random_generators

# Keep the old short name available for existing examples.
make_rngs = create_random_generators


def run_ga(problem, initial_population, controller, random_generators, budget=5000):
    """Run the search from a known population without the reference optimum.

    problem: dictionary with n (item count), weights, profits, and capacity
        (in the same units as the weights).
    initial_population: dictionary with masks and scores; 30 initial masks
        and their known weight, profit, and feasible scores.
    controller: selects fixed parameters, enabled adaptations, or a schedule.
    random_generators: six isolated random number generators.
    budget: number of new evaluations, including duplicates and infeasible
        candidates; the 30 initial scores are validated separately.

    Return a log containing candidates, generations, and a summary.
    """
    if not isinstance(controller, Controller):
        raise ValueError("Use a controller created by the factory function")
    if type(initial_population) is not dict or set(initial_population) != {"masks", "scores"}:
        raise ValueError("Initial population must contain masks and scores")
    return run_search(problem, initial_population["masks"], initial_population["scores"],
                      controller.profile, random_generators, budget,
                      tournament_schedule=controller.schedule)
