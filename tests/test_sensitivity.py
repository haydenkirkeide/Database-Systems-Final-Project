from flex.tree import Node
from flex.sensitivity import elasticSensitivity

def makeJoin(leftTable, rightTable, leftKey, rightKey):
    left = Node([leftTable])
    right = Node([rightTable])
    return Node([leftTable, rightTable], left, right, leftKey, rightKey)

def testDistinctTableJoin():
    metrics = {"a.id": 3, "b.id": 5}
    tree = makeJoin("a", "b", "a.id", "b.id")
    assert elasticSensitivity(tree, 0, metrics) == 5
    assert elasticSensitivity(tree, 2, metrics) == 7

def testSelfJoin():
    metrics = {"a.id": 3}
    tree = makeJoin("a", "a", "a.id", "a.id")
    assert elasticSensitivity(tree, 0, metrics) == 7

def testThreeTableChain():
    metrics = {"a.id": 2, "b.id": 3, "c.id": 4}
    inner = makeJoin("a", "b", "a.id", "b.id")
    outer = Node(["a", "b", "c"], inner, Node(["c"]), "b.id", "c.id")
    assert elasticSensitivity(inner, 0, metrics) == 3
    assert elasticSensitivity(outer, 0, metrics) == 12
    assert elasticSensitivity(outer, 1, metrics) == 20

def testChainWhereJoinedKeyDominates():
    metrics = {"a.id": 2, "b.id": 3, "c.id": 1}
    inner = makeJoin("a", "b", "a.id", "b.id")
    outer = Node(["a", "b", "c"], inner, Node(["c"]), "b.id", "c.id")
    assert elasticSensitivity(outer, 0, metrics) == 6
    assert elasticSensitivity(outer, 1, metrics) == 12

def testTriangleSelfJoinChain():
    metrics = {"edges.source": 65, "edges.dest": 65}
    e1 = Node(["e1"], table="edges")
    e2 = Node(["e2"], table="edges")
    e3 = Node(["e3"], table="edges")
    j1 = Node(["e1", "e2"], e1, e2, "e1.dest", "e2.source")
    j2 = Node(["e1", "e2", "e3"], j1, e3, "e2.dest", "e3.source")
    assert elasticSensitivity(j2, 0, metrics) == 12871
    assert elasticSensitivity(j2, 2, metrics) == 13669

def testPublicTableJoin():
    metrics = {"orders.k": 7, "nation.k": 4}
    orders = Node(["orders"])
    nation = Node(["nation"], public=True)
    tree = Node(["orders", "nation"], orders, nation, "orders.k", "nation.k")
    assert elasticSensitivity(tree, 0, metrics) == 4
    assert elasticSensitivity(tree, 50, metrics) == 4

def testPublicTableOnLeft():
    metrics = {"orders.k": 7, "nation.k": 4}
    nation = Node(["nation"], public=True)
    orders = Node(["orders"])
    tree = Node(["nation", "orders"], nation, orders, "nation.k", "orders.k")
    assert elasticSensitivity(tree, 3, metrics) == 4
