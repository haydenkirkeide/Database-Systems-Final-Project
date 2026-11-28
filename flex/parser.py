import sqlglot
from sqlglot import exp
from flex.tree import Node

class UnsupportedQuery(Exception):
    pass

class ParsedQuery:
    def __init__(self, tree, histogram, aliases):
        self.tree = tree
        self.histogram = histogram
        self.aliases = aliases

def conjuncts(expression):
    if expression is None:
        return []
    if isinstance(expression, exp.And):
        return conjuncts(expression.left) + conjuncts(expression.right)
    if isinstance(expression, exp.Paren):
        return conjuncts(expression.this)
    return [expression]

def resolveColumn(column, aliasToTable, schema):
    if column.table:
        if column.table not in aliasToTable:
            raise UnsupportedQuery("unknown alias " + column.table)
        return column.table, column.name
    owners = [a for a, t in aliasToTable.items() if column.name in schema.get(t, [])]
    if len(owners) != 1:
        raise UnsupportedQuery("cannot resolve column " + column.name)
    return owners[0], column.name

def equalityPairs(expression, aliasToTable, schema):
    pairs = []
    for part in conjuncts(expression):
        if isinstance(part, exp.EQ) and isinstance(part.left, exp.Column) and isinstance(part.right, exp.Column):
            try:
                a = resolveColumn(part.left, aliasToTable, schema)
                b = resolveColumn(part.right, aliasToTable, schema)
            except UnsupportedQuery:
                continue
            if a[0] != b[0]:
                pairs.append((a, b))
    return pairs

def tableOf(source):
    if not isinstance(source, exp.Table):
        raise UnsupportedQuery("only plain tables are supported in FROM/JOIN")
    return source.alias_or_name, source.name

def parseQuery(sql, schema, publicTables=()):
    root = sqlglot.parse_one(sql)
    if not isinstance(root, exp.Select):
        raise UnsupportedQuery("only SELECT is supported")
    fromClause = root.args.get("from_") or root.args.get("from")
    if fromClause is None:
        raise UnsupportedQuery("missing FROM")
    sources = [tableOf(fromClause.this)]
    onByAlias = {}
    for join in root.args.get("joins") or []:
        if join.args.get("kind") in ("CROSS",) and not join.args.get("on"):
            pass
        alias, name = tableOf(join.this)
        sources.append((alias, name))
        onByAlias[alias] = join.args.get("on")
    aliasToTable = {}
    for alias, name in sources:
        if alias in aliasToTable:
            raise UnsupportedQuery("duplicate alias " + alias)
        if name not in schema:
            raise UnsupportedQuery("unknown table " + name)
        aliasToTable[alias] = name
    aggregates = [e for e in root.expressions if e.find(exp.AggFunc)]
    if not aggregates or any(not isinstance(a.unalias(), exp.Count) for a in aggregates):
        raise UnsupportedQuery("only COUNT aggregation is supported")
    if any(a.unalias().args.get("this") is not None and isinstance(a.unalias().this, exp.Distinct) for a in aggregates):
        raise UnsupportedQuery("COUNT(DISTINCT ...) is not supported")
    whereExpr = root.args["where"].this if root.args.get("where") else None
    wherePairs = equalityPairs(whereExpr, aliasToTable, schema)

    def leaf(alias, name):
        return Node([alias], table=name, public=name in publicTables)

    current = leaf(*sources[0])
    for alias, name in sources[1:]:
        candidates = equalityPairs(onByAlias[alias], aliasToTable, schema) + wherePairs
        chosen = None
        for a, b in candidates:
            if a[0] == alias and b[0] in current.tables:
                chosen = (b, a)
            elif b[0] == alias and a[0] in current.tables:
                chosen = (a, b)
            if chosen:
                break
        if chosen is None:
            raise UnsupportedQuery("no equijoin condition connects " + alias)
        (leftAlias, leftCol), (rightAlias, rightCol) = chosen
        current = Node(current.tables + [alias], current, leaf(alias, name), leftAlias + "." + leftCol, rightAlias + "." + rightCol)
    histogram = root.args.get("group") is not None
    return ParsedQuery(current, histogram, aliasToTable)
