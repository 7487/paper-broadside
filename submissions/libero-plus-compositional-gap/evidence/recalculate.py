"""Recalculate LIBERO-Plus Finding 9 from public aggregate results."""

from fractions import Fraction
from math import erfc, sqrt

# arXiv:2510.13626v3, Table 1 and Appendix F Tables 8–9.
# Every 0.05 percentage point in Table 8 represents one success in 2,000 trials.
TRIALS = 2000
BASELINE = 1942  # 97.1% from Table 1, cross-checked against the heatmap.
SINGLE = {
    "Layout": 1435,
    "Background": 1715,
    "Light": 1642,
    "Camera": 1146,
    "Robot": 782,
    "Noise": 1430,
}
# Pair, reconstructed joint successes, reported p-value.
PAIRS = [
    ("Layout", "Background", 1140, 4.32e-2),
    ("Layout", "Light", 1144, 2.68e-1),
    ("Layout", "Camera", 719, 6.01e-3),
    ("Layout", "Robot", 488, 1.33e-2),
    ("Layout", "Noise", 891, 2.14e-3),
    ("Background", "Light", 1342, 1.24e-1),
    ("Background", "Camera", 754, 3.33e-7),
    ("Background", "Robot", 599, 2.74e-2),
    ("Background", "Noise", 1021, 6.07e-5),
    ("Light", "Camera", 793, 4.92e-4),
    ("Light", "Robot", 593, 9.48e-2),
    ("Light", "Noise", 1080, 3.34e-2),
    ("Camera", "Robot", 381, 9.31e-3),
    ("Camera", "Noise", 734, 1.90e-2),
    ("Robot", "Noise", 443, 1.59e-4),
]


def holm(p_values):
    adjusted = [0.0] * len(p_values)
    running_max = 0.0
    for rank, index in enumerate(sorted(range(len(p_values)), key=p_values.__getitem__)):
        running_max = max(running_max, (len(p_values) - rank) * p_values[index])
        adjusted[index] = min(1.0, running_max)
    return adjusted


def counterexample():
    baseline = Fraction(BASELINE, TRIALS)
    robot = Fraction(SINGLE["Robot"], TRIALS)
    noise = Fraction(SINGLE["Noise"], TRIALS)
    joint = Fraction(443, TRIALS)
    robot_spread = Fraction("0.26")
    noise_spread = (robot * noise - baseline * joint) / robot_spread
    strata = []
    for direction in (1, -1):
        robot_rate = robot + direction * robot_spread
        noise_rate = noise - direction * noise_spread
        assert 0 <= robot_rate <= baseline and 0 <= noise_rate <= baseline
        strata.append((baseline, robot_rate, noise_rate, robot_rate * noise_rate / baseline))

    pooled = tuple((a + b) / 2 for a, b in zip(*strata))
    assert pooled == (baseline, robot, noise, joint)
    print("\nSynthetic Robot × Noise strata, equal weights in each condition")
    print("             Clean   Robot   Noise   Joint  (success rate, %)")
    for label, rates in zip(("Stratum A", "Stratum B", "Pooled"), [*strata, pooled]):
        print(f"{label:10} " + " ".join(f"{float(rate * 100):7.3f}" for rate in rates))


def main():
    adjusted = holm([pair[3] for pair in PAIRS])
    print("Pair                  Cov ×100  Mult pp   Add pp   Chi²/Yates  p/Yates    p/Holm")
    negative_covariances = 0
    positive_additive = 0
    for (first, second, joint, _reported_p), adjusted_p in zip(PAIRS, adjusted):
        only_first, only_second = SINGLE[first], SINGLE[second]
        total = BASELINE + only_first + only_second + joint
        determinant = BASELINE * joint - only_first * only_second
        covariance = determinant / total**2
        multiplicative_gap = 100 * determinant / (BASELINE * TRIALS)
        additive_gap = 100 * (joint - only_first - only_second + BASELINE) / TRIALS
        denominator = (
            (BASELINE + only_first) * (BASELINE + only_second)
            * (joint + only_first) * (joint + only_second)
        )
        chi_squared = total * max(0.0, abs(determinant) - total / 2)**2 / denominator
        p_yates = erfc(sqrt(chi_squared / 2))
        negative_covariances += covariance < 0
        positive_additive += additive_gap > 0
        print(
            f"{first + ' × ' + second:22} {100 * covariance:8.2f} {multiplicative_gap:8.2f}"
            f" {additive_gap:8.2f} {chi_squared:11.4f} {p_yates:10.4g} {adjusted_p:9.4g}"
        )

    print(f"Negative covariance: {negative_covariances}/{len(PAIRS)}")
    print(f"Positive additive gap: {positive_additive}/{len(PAIRS)}")
    print(f"Reported p < 0.05: {sum(pair[3] < 0.05 for pair in PAIRS)}/{len(PAIRS)}")
    print(f"Holm-adjusted p < 0.05: {sum(p < 0.05 for p in adjusted)}/{len(PAIRS)}")
    counterexample()


if __name__ == "__main__":
    main()
