def metricFor(leaf, column, metrics):
    return metrics[leaf.table + "." + column]

def findLeaf(node, alias):
    for leaf in node.leaves():
        if leaf.tables[0] == alias:
            return leaf
    raise KeyError(alias)

def maxFreq(node, key, k, metrics):
    if node.isTable:
        column = key.split(".", 1)[1]
        base = metricFor(node, column, metrics)
        return base if node.public else base + k
    if key.split(".")[0] in node.left.tables:
        return maxFreq(node.left, key, k, metrics) * maxFreq(node.right, node.rightKey, k, metrics)
    return maxFreq(node.left, node.leftKey, k, metrics) * maxFreq(node.right, key, k, metrics)

def elasticSensitivity(node, k, metrics):
    if node.isTable:
        return 0 if node.public else 1
    leftSens = elasticSensitivity(node.left, k, metrics)
    rightSens = elasticSensitivity(node.right, k, metrics)
    leftFreq = maxFreq(node.left, node.leftKey, k, metrics)
    rightFreq = maxFreq(node.right, node.rightKey, k, metrics)
    if node.left.baseTables & node.right.baseTables:
        return leftFreq * rightSens + rightFreq * leftSens + leftSens * rightSens
    return max(leftFreq * rightSens, rightFreq * leftSens)
