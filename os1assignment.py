from collections import deque

# صيغة الملف المدخل
def load_from_file(path):
    """
    File format:
        # comments allowed
        P1 0 9 3      <- PID Arrival Burst [Priority]
        ...
        q 4           <- Round Robin quantum
    """
    procs, quantum = [], None
    # فتح الملف
    with open(path) as f:
        for raw in f:
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            key = parts[0].lower()

            if key == "q":
                quantum = int(parts[1])
            else:
                pid, at, bt = parts[0], int(parts[1]), int(parts[2])
                prio = int(parts[3]) if len(parts) > 3 else 0
                procs.append((pid, at, bt, prio))

    if not procs:
        raise ValueError("No processes found in file.")
    if quantum is None:
        raise ValueError("Missing 'q N' line in file.")
    return procs, quantum


# خوارزمية FCFS
def fcfs(procs):
    t, rows, gantt = 0, [], []
    # procs entries are (pid, arrival, burst, priority)
    for pid, at, bt, _ in sorted(procs, key=lambda p: (p[1], p[0])):
        t = max(t, at)
        rows.append((pid, at, bt, t, t + bt))
        gantt.append((pid, t, t + bt))
        t += bt
    return summarize(rows), gantt

# round ronin خوارزمية
def round_robin(procs, q):
    rem = {p[0]: p[2] for p in procs}
    start, end, t = {}, {}, 0
    gantt = []
    queue = deque()
    pending = sorted(procs, key=lambda p: (p[1], p[0]))   # sort by arrival, then pid

    while pending or queue:
        # يستعلم ما اذا وصلت جميع العمليات
        while pending and pending[0][1] <= t:
            queue.append(pending.pop(0)[0])
        if not queue:
            t = pending[0][1]
            continue

        # تشغيل أول عنصر وصل
        pid = queue.popleft()
        start.setdefault(pid, t)
        run = min(q, rem[pid])
        gantt.append((pid, t, t + run))
        t += run
        rem[pid] -= run

        # يستعلم ما اذا وصلت عمليات خلال فترة تنفيذ عملية، اذا كانت هناك تعليمات، فتتقدم على العملية التي تم استباقها
        while pending and pending[0][1] <= t:
            queue.append(pending.pop(0)[0])

        # إعادة ادراج العملية في طابور الانتظار، أو انهاءها
        if rem[pid]:
            queue.append(pid)
        else:
            end[pid] = t

    rows = [(pid, at, bt, start[pid], end[pid]) for pid, at, bt, _ in procs]
    return summarize(rows), gantt

# يضع العمليات في جدول بعد حسابها
def summarize(rows):
    # pid, arr, burst, start, completion, turnaround, waiting, response
    data = [(p, at, bt, st, ct,
             ct - at,
             ct - at - bt,
             st - at)
            for p, at, bt, st, ct in rows]
    n = len(data)
    avgs = {
        'waiting':    sum(r[6] for r in data) / n,
        'turnaround': sum(r[5] for r in data) / n,
        'response':   sum(r[7] for r in data) / n,
    }
    return data, avgs


# شكل الخرج
def show(title, result):
    data, avgs = result
    print(f"\n{title}\n" + "-" * 76)
    print(f"{'PID':<6}{'Arr':<6}{'Burst':<7}{'Start':<7}{'End':<7}"
          f"{'Turn':<7}{'Wait':<7}{'Resp':<7}")
    print("-" * 76)
    for p, a, b, s, c, tr, w, r in data:
        print(f"{p:<6}{a:<6}{b:<7}{s:<7}{c:<7}{tr:<7}{w:<7}{r:<7}")
    print("-" * 76)
    print(f"Avg Waiting: {avgs['waiting']:.2f}   "
          f"Avg Turnaround: {avgs['turnaround']:.2f}   "
          f"Avg Response: {avgs['response']:.2f}")


def draw_gantt(title, gantt):
    width = 10
    print(f"\nGantt Chart — {title}")
    border = "-" * (len(gantt) * width + 1)
    print(border)
    print("|" + "".join(f" {pid:^{width-2}} |" for pid, _, _ in gantt))
    print(border)
    print("".join(f"{s:<{width}}" for _, s, _ in gantt) + f"{gantt[-1][2]}")


def compare(fcfs_res, rr_res, q):
    f, r = fcfs_res[1], rr_res[1]
    print("\n" + "=" * 60)
    print(" COMPARISON: FCFS vs Round Robin")
    print("=" * 60)
    print(f"{'Metric':<24}{'FCFS':<14}{f'RR(q={q})':<14}{'Winner':<12}")
    print("-" * 60)
    for key, label in [('waiting', 'Avg Waiting'),
                       ('turnaround', 'Avg Turnaround'),
                       ('response', 'Avg Response')]:
        fv, rv = f[key], r[key]
        winner = "FCFS" if fv < rv else "Round Robin" if rv < fv else "Tie"
        print(f"{label:<24}{fv:<14.2f}{rv:<14.2f}{winner:<12}")
    print("-" * 60)

    fwins = sum(1 for k in f if f[k] < r[k])
    rwins = sum(1 for k in f if r[k] < f[k])
    if fwins > rwins:
        print(f"→ FCFS wins on {fwins}/3 metrics")
    elif rwins > fwins:
        print(f"→ Round Robin wins on {rwins}/3 metrics")
    else:
        print("→ Overall tie")



if __name__ == "__main__":
    import sys, os
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"

    if not os.path.exists(path):
        print(f"⚠️  '{path}' not found.")
        sys.exit(1)

    procs, q = load_from_file(path)
    print(f"Loaded {len(procs)} processes from '{path}' (quantum={q}).")

    fcfs_res, fcfs_g = fcfs(procs)
    rr_res,   rr_g   = round_robin(procs, q)

    show("FCFS", fcfs_res)
    draw_gantt("FCFS", fcfs_g)

    show(f"ROUND ROBIN (q={q})", rr_res)
    draw_gantt(f"Round Robin (q={q})", rr_g)

    compare(fcfs_res, rr_res, q)