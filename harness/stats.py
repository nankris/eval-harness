"""Small reproducible statistical helpers; bootstrap unit is the task."""
import math
import random
import statistics


def wilson(passes: int, total: int) -> tuple[float, float]:
    """Two-sided 95% Wilson interval for a binary proportion."""
    if total <= 0:
        raise ValueError('Need at least one observation')
    z = 1.959963984540054
    p = passes / total
    denominator = 1 + z*z/total
    center = (p + z*z/(2*total))/denominator
    half = z*math.sqrt(p*(1-p)/total + z*z/(4*total*total))/denominator
    return max(0., center-half), min(1., center+half)


def percentile(values: list[float], quantile: float) -> float:
    ordered = sorted(values)
    index = (len(ordered)-1)*quantile
    lo = int(index)
    hi = min(lo+1,len(ordered)-1)
    return ordered[lo] + (ordered[hi]-ordered[lo])*(index-lo)


def bootstrap_task_means(task_scores: dict[str, list[float]], draws: int = 2000,
                         seed: int = 731) -> tuple[float, float]:
    """Resample tasks; preserve all repeats of a sampled task together."""
    means = [statistics.mean(task_scores[key]) for key in sorted(task_scores)]
    if not means or draws < 1:
        raise ValueError('Need task scores and positive bootstrap draws')
    rng = random.Random(seed)
    samples = [statistics.mean(rng.choices(means,k=len(means))) for _ in range(draws)]
    return percentile(samples,0.025), percentile(samples,0.975)
