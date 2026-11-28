class Node:
    def __init__(self, tables, left=None, right=None, leftKey=None, rightKey=None, table=None, public=False):
        self.tables = tables
        self.left = left
        self.right = right
        self.leftKey = leftKey
        self.rightKey = rightKey
        self.public = public
        if left is None:
            self.table = table if table is not None else tables[0]
            self.baseTables = {self.table}
        else:
            self.table = None
            self.baseTables = left.baseTables | right.baseTables

    @property
    def isTable(self):
        return self.left is None

    def joinCount(self):
        if self.isTable:
            return 0
        return 1 + self.left.joinCount() + self.right.joinCount()

    def leaves(self):
        if self.isTable:
            return [self]
        return self.left.leaves() + self.right.leaves()
