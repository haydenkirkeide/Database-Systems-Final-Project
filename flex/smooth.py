import math
import numpy as np
from flex.sensitivity import elasticSensitivity

def smoothingBeta(epsilon, delta):
    return epsilon / (2 * math.log(2 / delta))

def defaultMaxK(tree, beta):
    joins = max(1, tree.joinCount())
    return int(math.ceil(joins * joins / beta)) + 1

def smoothSensitivity(tree, metrics, epsilon, delta, maxK=None, scale=1):
    beta = smoothingBeta(epsilon, delta)
    if maxK is None:
        maxK = defaultMaxK(tree, beta)
    best = 0.0
    for k in range(maxK + 1):
        value = math.exp(-beta * k) * elasticSensitivity(tree, k, metrics)
        if value > best:
            best = value
    return scale * best

def noiseScale(smooth, epsilon):
    return 2 * smooth / epsilon

def noisyAnswer(trueCount, tree, metrics, epsilon, delta, maxK=None, histogram=False, rng=None):
    rng = rng if rng is not None else np.random.default_rng()
    smooth = smoothSensitivity(tree, metrics, epsilon, delta, maxK, 2 if histogram else 1)
    return trueCount + rng.laplace(0, noiseScale(smooth, epsilon))

def defaultDelta(n, epsilon):
    return n ** (-epsilon * math.log(n))
