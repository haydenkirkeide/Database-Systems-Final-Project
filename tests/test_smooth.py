import math
from flex.tree import Node
from flex.smooth import smoothSensitivity

def makeJoin(leftTable, rightTable, leftKey, rightKey):
    return Node([leftTable, rightTable], Node([leftTable]), Node([rightTable]), leftKey, rightKey)

def testSmoothAtLeastLocal():
    metrics = {"a.id": 3, "b.id": 5}
    tree = makeJoin("a", "b", "a.id", "b.id")
    assert smoothSensitivity(tree, metrics, 1.0, 1e-6, 100) >= 5

def testSmoothMatchesManualMax():
    metrics = {"a.id": 3, "b.id": 5}
    tree = makeJoin("a", "b", "a.id", "b.id")
    beta = 1.0 / (2 * math.log(2 / 1e-6))
    expected = max(math.exp(-beta * k) * (5 + k) for k in range(101))
    assert abs(smoothSensitivity(tree, metrics, 1.0, 1e-6, 100) - expected) < 1e-9

def testSmallEpsilonFindsRealPeak():
    metrics = {"a.id": 3, "b.id": 5}
    tree = makeJoin("a", "b", "a.id", "b.id")
    beta = 0.1 / (2 * math.log(2 / 1e-6))
    expected = max(math.exp(-beta * k) * (5 + k) for k in range(5001))
    assert abs(smoothSensitivity(tree, metrics, 0.1, 1e-6) - expected) < 1e-6

def testHistogramDoublesSensitivity():
    from flex.tree import Node
    from flex.smooth import smoothSensitivity
    tree = Node(["a"])
    assert smoothSensitivity(tree, {}, 0.1, 1e-6, scale=2) == 2 * smoothSensitivity(tree, {}, 0.1, 1e-6)

def testDefaultDeltaIsTiny():
    from flex.smooth import defaultDelta
    assert 0 < defaultDelta(10 ** 5, 0.1) < 1e-3
