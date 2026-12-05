"""Contiguous memory allocator: free/allocated block list, placement, coalescing."""

from dataclasses import dataclass

from .strategies import STRATEGIES

RESERVED = "#"      # owner of the fixed separators between preset holes


@dataclass
class Block:
    start: int
    size: int
    owner: str = None       # None means the block is a hole
    requested: int = 0      # units the owner asked for (<= size)

    @property
    def free(self):
        return self.owner is None

    @property
    def end(self):
        return self.start + self.size


class Allocator:
    """Memory as an address-ordered list of blocks that always covers 0..size.

    unit is the allocation granularity: requests are rounded up to a multiple
    of it, and the rounding waste is internal fragmentation.
    """

    def __init__(self, size, strategy="first", unit=1):
        _positive("memory size", size)
        _positive("allocation unit", unit)
        if strategy not in STRATEGIES:
            raise ValueError(f"unknown strategy {strategy!r}; choose from {list(STRATEGIES)}")
        self.size, self.strategy, self.unit = size, strategy, unit
        self.blocks = [Block(0, size)]
        self.cursor = 0

    @classmethod
    def from_holes(cls, sizes, strategy="first", unit=1):
        """Start with separate holes of the given sizes (textbook exercises).

        A 1-unit reserved block sits between neighbours so they never merge.
        """
        if not sizes:
            raise ValueError("holes must be a non-empty list")
        for s in sizes:
            _positive("hole size", s)
        memory = cls(sum(sizes) + len(sizes) - 1, strategy, unit)
        memory.blocks, address = [], 0
        for i, s in enumerate(sizes):
            if i:
                memory.blocks.append(Block(address, 1, RESERVED, 1))
                address += 1
            memory.blocks.append(Block(address, s))
            address += s
        return memory

    def holes(self):
        return [b for b in self.blocks if b.free]

    def find(self, owner):
        return next((b for b in self.blocks if b.owner == owner), None)

    def rounded(self, size):
        return -(-size // self.unit) * self.unit

    def allocate(self, owner, size):
        """Place a request. Returns the new block, or None if no hole is big enough."""
        _positive("request size", size)
        if owner is None or owner == RESERVED:
            raise ValueError(f"invalid block id {owner!r}")
        if self.find(owner):
            raise ValueError(f"{owner!r} is already allocated")
        need = self.rounded(size)
        hole = STRATEGIES[self.strategy](self.holes(), need, self.cursor)
        if hole is None:
            return None
        i = self.blocks.index(hole)
        block = Block(hole.start, need, owner, size)
        rest = [Block(block.end, hole.size - need)] if hole.size > need else []
        self.blocks[i:i + 1] = [block] + rest
        self.cursor = block.end
        return block

    def free(self, owner):
        """Release a block and merge it with any adjacent holes. Returns the hole."""
        block = self.find(owner)
        if block is None or owner is None or owner == RESERVED:
            raise ValueError(f"{owner!r} is not allocated")
        i = self.blocks.index(block)
        block.owner, block.requested = None, 0
        if i + 1 < len(self.blocks) and self.blocks[i + 1].free:
            block.size += self.blocks.pop(i + 1).size
        if i > 0 and self.blocks[i - 1].free:
            self.blocks[i - 1].size += self.blocks.pop(i).size
            block = self.blocks[i - 1]
        return block


def _positive(name, value):
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"{name} must be a positive whole number, got {value!r}")
