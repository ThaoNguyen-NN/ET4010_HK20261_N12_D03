
# Simulation Core – Development Progress

**Project:** ET4010_HK20261_N12_D03  
**Owner:** Person 1 – Simulation Core  
**Last updated:** 2026-12-09

## 1. Completed work

| Component | Implementation | Evidence |
|---|---|---|
| Simulation Clock | Global simulation time in milliseconds | `src/core/clock.py` |
| Event Model | Event, EventRequest, Frame, TrafficUpdate | `src/core/event.py` |
| Event Queue | Priority queue using heapq; ordering by time, priority, sequence | `src/core/event_queue.py` |
| Configuration | Configuration validation | `src/core/config.py` |
| Random Number Generator | Seeded RNG support | `src/traffic/rng.py` |
| Traffic Source | Frame generation and traffic updates | `src/traffic/traffic_source.py` |

## 2. Unit Test Results

- Total tests: 71
- Passed: 71
- Failed: 0

Command:

```bash
python -m pytest tests -q
```

## 3. Pending work

- [ ] Finalize Interface Contract with the team.
- [ ] Implement `run(config)` stub.
- [ ] Complete simulation lifecycle and frame accounting.
- [ ] Implement warm-up and measurement handling.
- [ ] Integrate Channel, CSMA/CD and ALOHA modules.
- [ ] Run integration and end-to-end tests.

## 4. Important files

- `docs/INTERFACES.md` – Module interface contract.
- `src/core/` – Simulation Core components.
- `src/traffic/` – Traffic generation and RNG.
- `tests/` – Unit tests.

## 5. Notes

The current implementation covers the foundational components.
The full simulation runner and cross-module integration are not yet completed.
The interface contract remains pending team approval.
