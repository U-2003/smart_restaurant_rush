from flask import Flask, render_template, request

app = Flask(__name__)

# ─────────────────────────────────────────
# SCHEDULING ALGORITHM FUNCTIONS
# ─────────────────────────────────────────

def fcfs(orders):
    """
    First-Come, First-Served:
    We process orders exactly in the order they arrived.
    No sorting needed — just calculate times in sequence.
    """
    time = 0
    results = []

    for order in orders:
        name       = order['name']
        burst      = order['burst']   # how long to cook (minutes)
        arrival    = order['arrival'] # when the order arrived

        # If chef is free before this order arrived, chef waits
        if time < arrival:
            time = arrival

        waiting_time    = time - arrival
        completion_time = time + burst
        turnaround_time = completion_time - arrival

        results.append({
            'name'           : name,
            'arrival'        : arrival,
            'burst'          : burst,
            'waiting_time'   : waiting_time,
            'turnaround_time': turnaround_time,
            'completion_time': completion_time
        })

        time = completion_time  # chef's clock moves forward

    return results


def sjf(orders):
    """
    Shortest Job First:
    Among all orders that have already arrived,
    the chef always picks the one with the shortest cook time.
    This minimizes average waiting time.
    """
    orders = sorted(orders, key=lambda x: x['arrival'])  # sort by arrival first
    completed = []
    time = 0
    remaining = orders.copy()

    while remaining:
        # Find orders that have arrived by current time
        available = [o for o in remaining if o['arrival'] <= time]

        if not available:
            # No order has arrived yet — chef waits
            time = remaining[0]['arrival']
            available = [o for o in remaining if o['arrival'] <= time]

        # Pick the shortest cooking time among available orders
        shortest = min(available, key=lambda x: x['burst'])
        remaining.remove(shortest)

        name       = shortest['name']
        burst      = shortest['burst']
        arrival    = shortest['arrival']

        waiting_time    = time - arrival
        completion_time = time + burst
        turnaround_time = completion_time - arrival

        completed.append({
            'name'           : name,
            'arrival'        : arrival,
            'burst'          : burst,
            'waiting_time'   : waiting_time,
            'turnaround_time': turnaround_time,
            'completion_time': completion_time
        })

        time = completion_time

    return completed

def priority_scheduling(orders):
    """
    Priority Scheduling (Non-Preemptive):
    Among all orders that have already arrived,
    the chef picks the one with the HIGHEST priority
    (lower number = higher priority, like VIP = 1).
    """
    orders = sorted(orders, key=lambda x: x['arrival'])
    completed = []
    time = 0
    remaining = orders.copy()

    while remaining:
        available = [o for o in remaining if o['arrival'] <= time]

        if not available:
            time = remaining[0]['arrival']
            available = [o for o in remaining if o['arrival'] <= time]

        chosen = min(available, key=lambda x: x['priority'])
        remaining.remove(chosen)

        name     = chosen['name']
        burst    = chosen['burst']
        arrival  = chosen['arrival']
        priority = chosen['priority']

        waiting_time    = time - arrival
        completion_time = time + burst
        turnaround_time = completion_time - arrival

        completed.append({
            'name'           : name,
            'arrival'        : arrival,
            'burst'          : burst,
            'priority'       : priority,
            'waiting_time'   : waiting_time,
            'turnaround_time': turnaround_time,
            'completion_time': completion_time
        })

        time = completion_time

    return completed

def srtf(orders):
    """
    Shortest Remaining Time First (Preemptive SJF):
    At every minute, the chef checks all arrived orders and
    works on whichever has the SHORTEST REMAINING cook time.
    The chef can pause an order if a shorter one arrives.
    """
    orders = sorted(orders, key=lambda x: x['arrival'])
    n = len(orders)

    remaining = [o['burst'] for o in orders]
    arrival   = [o['arrival'] for o in orders]
    names     = [o['name'] for o in orders]

    completion_time = [0] * n
    time = 0
    completed_count = 0

    while completed_count < n:
        available_idx = [i for i in range(n) if arrival[i] <= time and remaining[i] > 0]

        if not available_idx:
            future_arrivals = [arrival[i] for i in range(n) if remaining[i] > 0]
            time = min(future_arrivals)
            continue

        current = min(available_idx, key=lambda i: remaining[i])

        remaining[current] -= 1
        time += 1

        if remaining[current] == 0:
            completion_time[current] = time
            completed_count += 1

    results = []
    for i in range(n):
        burst = orders[i]['burst']
        ct    = completion_time[i]
        tat   = ct - arrival[i]
        wt    = tat - burst

        results.append({
            'name'           : names[i],
            'arrival'        : arrival[i],
            'burst'          : burst,
            'waiting_time'   : wt,
            'turnaround_time': tat,
            'completion_time': ct
        })

    return results

def round_robin(orders, quantum):
    """
    Round Robin:
    Each order gets a fixed time slice (quantum).
    Chef rotates through all active orders giving each
    exactly 'quantum' minutes at a time until all done.
    """
    from collections import deque

    orders = sorted(orders, key=lambda x: x['arrival'])
    n = len(orders)

    remaining_burst = [o['burst'] for o in orders]
    arrival_times   = [o['arrival'] for o in orders]
    names           = [o['name'] for o in orders]

    completion_time = [0] * n
    time = 0
    queue = deque()
    visited = [False] * n
    i = 0  # index into sorted orders

    # Add first order
    queue.append(0)
    visited[0] = True

    while queue:
        idx = queue.popleft()

        # How much time does this order get this turn?
        run_time = min(quantum, remaining_burst[idx])
        time += run_time
        remaining_burst[idx] -= run_time

        # Add any new orders that arrived during this time slice
        while i + 1 < n and arrival_times[i + 1] <= time:
            i += 1
            if not visited[i]:
                queue.append(i)
                visited[i] = True

        if remaining_burst[idx] > 0:
            # Order not done — put back in queue
            queue.append(idx)
        else:
            completion_time[idx] = time
            # Check if any new orders arrived
            while i + 1 < n and arrival_times[i + 1] <= time:
                i += 1
                if not visited[i]:
                    queue.append(i)
                    visited[i] = True

    results = []
    for idx in range(n):
        arrival    = arrival_times[idx]
        burst      = orders[idx]['burst']
        ct         = completion_time[idx]
        tat        = ct - arrival
        wt         = tat - burst

        results.append({
            'name'           : names[idx],
            'arrival'        : arrival,
            'burst'          : burst,
            'waiting_time'   : wt,
            'turnaround_time': tat,
            'completion_time': ct
        })

    return results


# ─────────────────────────────────────────
# FLASK ROUTES
# ─────────────────────────────────────────

@app.route('/', methods=['GET', 'POST'])
def index():
    results   = []
    algorithm = ''
    avg_wt    = 0
    avg_tat   = 0
    quantum   = 2
    orders    = []

    if request.method == 'POST':
        # Read which algorithm the user chose
        algorithm = request.form.get('algorithm')

        # Read all the order rows from the form
        names      = request.form.getlist('name[]')
        bursts     = request.form.getlist('burst[]')
        arrivals   = request.form.getlist('arrival[]')
        priorities = request.form.getlist('priority[]')

        # Build a list of order dictionaries
        orders = []
        for i in range(len(names)):
            if names[i].strip() == '':
                continue
            try:
                priority_val = int(priorities[i]) if i < len(priorities) and priorities[i].strip() != '' else 1
            except:
                priority_val = 1
            orders.append({
                'name'    : names[i].strip(),
                'burst'   : int(bursts[i]),
                'arrival' : int(arrivals[i]),
                'priority': priority_val
            })

        if not orders:
            return render_template('index.html', error="Please add at least one order.")

        # Run the chosen algorithm
        if algorithm == 'FCFS':
            results = fcfs(orders)
        elif algorithm == 'SJF':
            results = sjf(orders)
        elif algorithm == 'SRTF':
            results = srtf(orders)
        elif algorithm == 'PR':
            results = priority_scheduling(orders)
        elif algorithm == 'RR':
            quantum = int(request.form.get('quantum', 2))
            results = round_robin(orders, quantum)

        # Calculate averages
        if results:
            avg_wt  = round(sum(r['waiting_time']    for r in results) / len(results), 2)
            avg_tat = round(sum(r['turnaround_time']  for r in results) / len(results), 2)

    return render_template('index.html',
                           results=results,
                           algorithm=algorithm,
                           avg_wt=avg_wt,
                           avg_tat=avg_tat,
                           quantum=quantum,
                           orders=orders)


if __name__ == '__main__':
    app.run(debug=True)