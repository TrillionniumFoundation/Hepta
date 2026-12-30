"""Structural and language checks restricted to the patterns in this experiment."""
from collections import deque
from functools import lru_cache
from vectors import MISSING, frame, q, words

PATTERNS = ('a', 'cat', '红X', 'é', '[a-f]', '[0-9]', 'a|b', 'a+', 'b?')
SUBJECTS = ('', 'b', 'aaa', '🔆cat', 'bridge', '3xl', '红X', 'Éé', 'nomatch', '!!!')


def tree(expr):
    """Prefix nodes, followed by source spans in UTF-8 byte coordinates."""
    text = expr.encode()
    nodes, spans = [], []

    def append(op, children, a, b, c, start, end, u=0, v=0):
        nodes.append(q(op, children, a, b, c, 0, 0, int(children > 0)))
        spans.append(q(start, end, u, v))

    def leaf(ch, start):
        append(2, 0, ord(ch), 0, 0, start, start+len(ch.encode()))

    if expr.startswith('['):
        append(7, 1, 0, 0, 0, 0, len(text))
        append(14, 0, ord(expr[1]), ord(expr[3]), 0, 1, 4, 2, 3)
    elif expr == 'a|b':
        append(10, 2, 0, 0, 0, 0, 3)
        leaf('a', 0)
        leaf('b', 2)
    elif expr.endswith(('?', '+')):
        plus = expr.endswith('+')
        append(8, 1, plus, MISSING if plus else 1, 1, 0, 2)
        leaf(expr[0], 0)
    else:
        if len(expr) > 1:
            append(11, len(expr), 0, 0, 0, 0, len(text))
        at = 0
        for ch in expr:
            leaf(ch, at)
            at += len(ch.encode())
    return (frame(b'HRGTRE02', len(nodes), 0, int(len(nodes) > 1), 0, len(text), 32, 0)
            + b''.join(nodes+spans)+text)


def hir(expr):
    """Concatenations become one literal. Adjacent ASCII alternatives merge."""
    if expr.startswith('[') or expr == 'a|b':
        a, b = (expr[1], expr[3]) if expr[0] == '[' else (expr[0], expr[2])
        payload = q(ord(a), ord(b))
        nodes = [q(2, 0, 0, 0, 0, 0, 16, 1, 1, 3, 0, 0)]
    else:
        repeat = expr.endswith(('?', '+'))
        payload = (expr[0] if repeat else expr).encode()
        n = len(payload)
        nodes = [q(1, 0, 0, 0, 0, 0, n, n, n, 3, 0, 0)]
        if repeat:
            plus = expr.endswith('+')
            nodes.insert(0, q(5, 1, plus, MISSING if plus else 1, 1, 0, 0,
                              plus, int(not plus), 1 if plus else 3, 0, 0))
    return frame(b'HRGHIR01', len(nodes), 0, len(nodes)-1, len(payload), 0, 0, 0)+b''.join(nodes)+payload


def need(value, detail):
    if not value:
        raise ValueError(detail)


def automaton(data):
    """Read the actual fixed-format HRGNFA01, normalizing capture actions to epsilon."""
    n, extra, cost, anchored, search, final, flag = words(data, 8, 7)
    at = (n+1)*64
    need(data[:8] == b'HRGNFA01' and 0 < n <= 32 and at <= len(data), 'NFA frame')
    need(flag == 0 and cost == 32*n+extra and max(anchored, search, final) < n, 'NFA header')
    eps = [set() for _ in range(n)]
    edges = [[] for _ in range(n)]
    accepted = []
    for state in range(n):
        op, a, b, target, where, count, u, v = words(data, (1+state)*64, 8)
        need(not (u or v) and where == at and count <= 8 and target < n, 'NFA offsets')
        if op in (2, 6, 7):
            need(not (a or b or target) and count, 'NFA edge count')
            for _ in range(count):
                lo, hi, to = words(data, at, 3)
                need(lo <= hi <= 255 and to < n, 'NFA transition')
                if op == 2:
                    edges[state].append((lo, hi, to))
                else:
                    need(lo == hi == 0, 'NFA split')
                    eps[state].add(to)
                at += 24
        else:
            need(count == 0 and a <= b <= 255, 'NFA scalar state')
            if op == 1:
                edges[state].append((a, b, target))
            elif op in (0, 4, 5):
                need(a == b == 0, 'epsilon')
                eps[state].add(target)
            elif op == 9:
                need(a == b == target == 0, 'accept')
                accepted.append(state)
            else:
                raise ValueError('unsupported NFA state')
    need(at == len(data) and accepted == [final], 'NFA extent')

    @lru_cache(None)
    def closure(states):
        todo, reached = list(states), set(states)
        while todo:
            for s in eps[todo.pop()]:
                if s not in reached:
                    reached.add(s)
                    todo.append(s)
        return frozenset(reached)

    def advance(states, ch):
        return closure(frozenset(t for s in states for l, h, t in edges[s] if l <= ch <= h))

    return closure(frozenset([anchored])), closure(frozenset([search])), final, advance


def check(expr, image):
    """Explore all reachable pairs of state sets over all 256 bytes, including cycles."""
    need(expr in PATTERNS, 'pattern')
    anchored, search, accept, advance = automaton(image)
    if expr.startswith('['):
        alphabet = [set(range(ord(expr[1]), ord(expr[3])+1))]
    elif expr == 'a|b':
        alphabet = [{ord('a'), ord('b')}]
    elif expr in ('b?', 'a+'):
        alphabet = [{ord(expr[0])}]
    else:
        alphabet = [{b} for b in expr.encode()]
    end = len(alphabet)

    def product(start, anywhere):
        initial = (start, frozenset([0]))
        todo, seen = deque([initial]), {initial}
        while todo:
            here, ref = todo.popleft()
            hit = end in ref or (expr == 'b?' and 0 in ref)
            need((accept in here) == hit, (expr, anywhere, 'recognition'))
            if anywhere and hit:
                # Search is existential. A prior accepted prefix settles all suffixes.
                continue
            for ch in range(256):
                nxt = {i+1 for i in ref if i < end and ch in alphabet[i]}
                if expr == 'a+' and end in ref and ch == ord('a'):
                    nxt.add(end)
                if anywhere:
                    nxt.add(0)
                pair = (advance(here, ch), frozenset(nxt))
                if pair not in seen:
                    seen.add(pair)
                    todo.append(pair)
        return len(seen)

    return dict(full_pairs=product(anchored, False), search_pairs=product(search, True))
