import os


def _pruned_subsets(items, cap):
    from itertools import repeat
    from operator import add
    ws = [0]
    vs = [0]
    for w, v in items:
        ws += list(map(add, ws, repeat(w)))
        vs += list(map(add, vs, repeat(v)))
    pairs = list(zip(ws, vs))
    pairs.sort()
    pw = []
    pv = []
    best = -1
    for w, v in pairs:
        if w > cap:
            break
        if v > best:
            pw.append(w)
            pv.append(v)
            best = v
    return pw, pv


def _meet_in_the_middle(items, cap):
    from bisect import bisect_right
    half = len(items) // 2
    pw1, pv1 = _pruned_subsets(items[:half], cap)
    pw2, pv2 = _pruned_subsets(items[half:], cap)
    ans = 0
    for w, v in zip(pw1, pv1):
        cand = v + pv2[bisect_right(pw2, cap - w) - 1]
        if cand > ans:
            ans = cand
    return ans


def _frontier(items, cap, limit=4096):
    """Pareto frontier of nondominated (weight, value) pairs.

    Returns the optimum, or None if the frontier grows past `limit`
    (caller falls back to meet-in-the-middle).  For random large
    weights/values the frontier stays tiny and this is far faster
    than enumerating subsets; for correlated data it can explode,
    hence the cap.
    """
    from bisect import bisect_right
    fw = [0]
    fv = [0]
    for w, v in items:
        m = bisect_right(fw, cap - w)
        nw = []
        nv = []
        append_w = nw.append
        append_v = nv.append
        i = 0
        j = 0
        n = len(fw)
        best = -1
        while i < n or j < m:
            if j >= m or (i < n and fw[i] <= fw[j] + w):
                cw = fw[i]
                cv = fv[i]
                i += 1
            else:
                cw = fw[j] + w
                cv = fv[j] + v
                j += 1
            if cv > best:
                append_w(cw)
                append_v(cv)
                best = cv
        if len(nw) > limit:
            return None
        fw = nw
        fv = nv
    return fv[-1]


def _dp_capacity(items, cap, total_value):
    # Collapse by weight when there are far more items than capacities:
    # for a fixed weight only the best cap//w values can ever be used.
    if cap <= 5000 and len(items) > 500 and len(items) > 4 * cap:
        groups = {}
        for w, v in items:
            g = groups.get(w)
            if g is None:
                groups[w] = [v]
            else:
                g.append(v)
        kept = []
        for w, vals in groups.items():
            vals.sort(reverse=True)
            kept.extend((w, v) for v in vals[:cap // w])
        items = kept
        total_value = sum(v for _, v in items)
    # Packed DP: the whole row lives in one big integer, one byte-aligned
    # field per capacity, each field wide enough that values stay below
    # its top (guard) bit.  Adding v to every field, shifting by w fields
    # and taking the per-field maximum are then a handful of C big-int
    # operations instead of a Python-level loop over capacities.
    b = (total_value.bit_length() + 8) // 8
    f = b * 8
    ones = int.from_bytes((b'\x01' + b'\x00' * (b - 1)) * (cap + 1),
                          'little')
    guard = ones << (f - 1)
    full = (1 << (f * (cap + 1))) - 1
    dp = 0
    for w, v in items:
        cand = ((dp + v * ones) << (w * f)) & full
        # Guard bit of (dp|guard)-cand is set exactly where dp >= cand;
        # expand those guard bits to full field masks and select.
        g = ((dp | guard) - cand) & guard
        mask = (g << 1) - (g >> (f - 1))
        dp = cand ^ ((dp ^ cand) & mask)
    return (dp >> (cap * f)) & ((1 << f) - 1)


def _dp_value(items, cap, total_value):
    # Collapse by value when there are far more items than values:
    # for a fixed value only the lightest items can ever be used, and
    # only as many as can jointly fit under the capacity.
    if len(items) > 2000:
        groups = {}
        for w, v in items:
            g = groups.get(v)
            if g is None:
                groups[v] = [w]
            else:
                g.append(w)
        kept = []
        for v, ws in groups.items():
            ws.sort()
            room = cap
            for w in ws:
                if w > room:
                    break
                kept.append((w, v))
                room -= w
        items = kept
        total_value = sum(v for _, v in items)
    # Packed DP as in _dp_capacity, but field x holds the minimum weight
    # achieving value x (cap+1 = infeasible sentinel), fields are wide
    # enough for sentinel+weight, and the per-field minimum is selected.
    b = (cap.bit_length() + 9) // 8
    f = b * 8
    ones = int.from_bytes((b'\x01' + b'\x00' * (b - 1)) *
                          (total_value + 1), 'little')
    guard = ones << (f - 1)
    full = (1 << (f * (total_value + 1))) - 1
    over = cap + 1
    dp = over * (ones - 1)  # field 0 is 0, every other field is `over`
    low = {}
    denom = (1 << f) - 1
    for w, v in items:
        # Candidate fields below v are invalid; fill them with `over`
        # so the minimum ignores them (cached per distinct v).
        fill = low.get(v)
        if fill is None:
            fill = over * (((1 << (v * f)) - 1) // denom) if v else 0
            low[v] = fill
        cand = (((dp + w * ones) << (v * f)) & full) | fill
        g = ((dp | guard) - cand) & guard
        mask = (g << 1) - (g >> (f - 1))
        dp = dp ^ ((dp ^ cand) & mask)
    # Guard bits of (cap|guard)-dp mark fields whose weight fits; the
    # highest such field is the answer.
    g = (((cap * ones) | guard) - dp) & guard
    return (g.bit_length() - f) // f


def solve_case(cap, ws, vs):
    if not ws or cap == 0:
        return 0
    if max(ws) <= cap:
        total_w = sum(ws)
        total_v = sum(vs)
        if total_w <= cap:
            return total_v
        if min(vs) > 0:
            items = list(zip(ws, vs))
        else:
            items = [(w, v) for w, v in zip(ws, vs) if v]
            if not items:
                return 0
            total_w = sum(w for w, _ in items)
            if total_w <= cap:
                return total_v
    else:
        items = [(w, v) for w, v in zip(ws, vs) if w <= cap and v]
        if not items:
            return 0
        total_w = sum(w for w, _ in items)
        total_v = sum(v for _, v in items)
        if total_w <= cap:
            return total_v
    n = len(items)
    # Packed-DP cost grows with cells times field width in bytes;
    # meet-in-the-middle enumerates/prunes subsets in Python, which is
    # far pricier per subset, hence the large coefficient.
    cap_cost = n * (cap + 1) * ((total_v.bit_length() + 8) // 8)
    val_cost = n * (total_v + 1) * ((cap.bit_length() + 9) // 8)
    mitm_cost = (1 << ((n + 1) // 2)) * 100 if n <= 40 else None
    if mitm_cost is not None and mitm_cost <= cap_cost and mitm_cost <= val_cost:
        ans = _frontier(items, cap)
        if ans is not None:
            return ans
        return _meet_in_the_middle(items, cap)
    if cap_cost <= val_cost:
        return _dp_capacity(items, cap, total_v)
    return _dp_value(items, cap, total_v)


def main():
    names = [x for x in os.listdir('/input') if x.endswith('.in')]
    name = sorted(names)[0]
    with open('/input/' + name, 'rb') as f:
        nums = list(map(int, f.read().split()))
    if not nums:
        answers = []
    else:
        answers = []
        p = 1
        for _ in range(nums[0]):
            n = nums[p]
            cap = nums[p + 1]
            p += 2
            end = p + 2 * n
            answers.append(str(solve_case(cap, nums[p:end:2],
                                           nums[p + 1:end:2])))
            p = end
    os.makedirs('/output', exist_ok=True)
    with open('/output/' + name[:-3] + '.out', 'w') as f:
        if answers:
            f.write('\n'.join(answers) + '\n')


if __name__ == '__main__':
    main()
