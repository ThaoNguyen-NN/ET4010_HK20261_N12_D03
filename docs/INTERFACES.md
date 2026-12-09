# Simulation Core – Interface Contract

**Project:** ET4010_HK20261_N12_D03
**Module:** Simulation Core
**Owner:** Người 1 – Simulation Core
**Version:** 1.1
**Status:** Proposed – Pending Team Approval
**Last Updated:** 2026-12-09

---

## 1. Purpose and Scope

This document defines the interface contract between Simulation Core and the other modules.

The project implements a Discrete-Event Simulation (DES) of shared-medium random access protocols:

- CSMA/CD
- Pure ALOHA
- Slotted ALOHA

The CSMA/CD model represents half-duplex shared-medium behavior. Full-duplex switched Ethernet is out of scope.

The simulation models:

- Frame generation
- Medium access
- Transmission
- Propagation delay
- Collision occurrence and detection
- Retransmission and backoff
- Successful delivery and frame drop
- Simulation measurements and output generation

Simulation Core is responsible for global simulation time, event scheduling and dispatch, module coordination, simulation lifecycle, frame accounting, metrics, and output.

Protocol-specific MAC behavior belongs to Node. Physical shared-medium behavior belongs to Channel. Traffic Source generates frames and their arrival events.

Any change to a shared interface must be reviewed by the affected module owners before implementation.

## 2. Architecture and Responsibilities

### 2.1 Simulation Core

Simulation Core is responsible for:

- Loading and validating configuration.
- Initializing modules.
- Maintaining global simulation time.
- Owning and controlling the Event Queue.
- Dispatching each event to the appropriate module.
- Coordinating Node, Channel, Traffic Source, and RNG.
- Maintaining frame lifecycle records and measurement cohort membership.
- Collecting counters and calculating metrics.
- Writing trace, CSV, and JSON outputs.

Core is the only module authorized to insert events into Event Queue.

### 2.2 Node

Node is responsible for:

- Maintaining its own MAC state.
- Maintaining its frame queue.
- Applying the selected protocol's medium-access rules.
- Requesting transmission when permitted by the protocol.
- Handling collision notifications and final transmission results.
- Managing retransmission limits and backoff.
- Returning EventRequest objects to Core.

Node must not directly modify Event Queue.

### 2.3 Channel

Channel is responsible for:

- Modeling the shared transmission medium.
- Modeling transmission duration.
- Modeling propagation delay.
- Tracking active transmissions.
- Determining physical collision occurrence.
- Modeling collision detection and transmission termination.
- Providing node-specific medium state.
- Returning ChannelUpdate objects to Core.

Channel does not decide a node's retry count, backoff algorithm, or protocol-specific retransmission policy.

### 2.4 Traffic Source

Traffic Source is responsible for:

- Generating frames according to the configured traffic model.
- Producing frame-generation event requests.
- Using the RNG instances supplied by Core.
- Supporting the configured traffic models: SATURATED, POISSON, and SCHEDULED.

Traffic Source must return EventRequest objects. It must not insert events directly into Event Queue.

### 2.5 Event Queue

Event Queue is responsible for storing and retrieving events in deterministic order.

Event Queue assigns the sequence number when an event is inserted. Core is the only module allowed to call the Queue insertion method.

### 2.6 RNG

Core initializes deterministic RNG instances from the configured seed and supplies them to modules.

Modules must not create unseeded random generators. Random decisions must use the supplied RNG instances so that a simulation can be reproduced using the same configuration and seed.

## 3. Project-wide Conventions

### 3.1 Time Unit

All simulation time values use milliseconds (ms).

### 3.2 Identifiers

- `node_id`: identifies a node.
- `frame_id`: uniquely identifies a frame within one simulation run.
- `sequence`: uniquely identifies an inserted event within one simulation run.
- `attempt_number`: starts at 1 for the initial transmission attempt.

### 3.3 Measurement Interval

The simulation measurement interval is:

`[t_warmup_ms, t_sim_ms)`

The measurement cohort consists of frames generated in this interval.

Frames generated before `t_warmup_ms` are excluded from cohort metrics, even if they complete during the measurement interval.

A frame generated exactly at `t_warmup_ms` belongs to the measurement cohort.

A frame generated exactly at `t_sim_ms` does not belong to the measurement cohort.

Events with `time_ms >= t_sim_ms` are not processed.

## 4. Configuration Contract

### 4.1 Required Top-level Fields

The configuration must contain:

| Field | Type | Description |
|---|---|---|
| `id` | string | Scenario identifier |
| `num_nodes` | integer | Number of nodes; must be positive |
| `is_saturated` | boolean | Whether the scenario uses saturated traffic |
| `t_sim_ms` | number | Simulation end time; must be positive |
| `t_warmup_ms` | number | Warm-up duration; must satisfy `0 <= t_warmup_ms < t_sim_ms` |
| `max_retries` | integer | Maximum retransmissions after the initial attempt; must be non-negative |
| `protocol` | string | `CSMA_CD`, `PURE_ALOHA`, or `SLOTTED_ALOHA` |
| `seed` | integer | Deterministic random seed |

Booleans must not be accepted where a numeric value is required.

### 4.2 Channel Configuration

The `channel` object is required.

| Field | Type | Description |
|---|---|---|
| `data_rate_bps` | number | Channel data rate in bits per second; must be positive |
| `propagation_delay_ms` | number | One-way propagation delay in milliseconds; must be non-negative |

Transmission duration is calculated as:

`transmission_duration_ms = 1000 * frame_size_bits / data_rate_bps`

### 4.3 Traffic Configuration

The `traffic` object is required.

Common fields:

| Field | Type | Description |
|---|---|---|
| `model` | string | `SATURATED`, `POISSON`, or `SCHEDULED` |
| `frame_size_bits` | integer | Frame size in bits; must be positive |

Additional fields depend on the selected model:

- `SATURATED`: each node always has another frame available for transmission when its MAC state permits it.
- `POISSON`: requires `offered_load`, representing aggregate normalized new offered load G.
- `SCHEDULED`: requires `arrivals`, defining the configured frame arrival times and node assignments.

For POISSON traffic, the aggregate frame generation rate is:

`lambda_total = offered_load * data_rate_bps / frame_size_bits`

The per-node generation rate for equally distributed traffic is:

`lambda_node = lambda_total / num_nodes`

Rates above are in frames per second. Inter-arrival times must be converted consistently to milliseconds.

For SATURATED traffic, Traffic Source must ensure that a node has another frame available after its previous frame reaches a final outcome. The exact replenishment callback must follow the Traffic Source interface in Section 7.4.

`is_saturated` and `traffic.model` must be consistent. If they conflict, configuration validation must reject the configuration rather than silently choosing one.

### 4.4 Protocol Configuration

The `protocol_config` object contains settings specific to the selected protocol.

Examples include:

- CSMA/CD: retry/backoff-related settings and IFG settings.
- Pure ALOHA: protocol-specific timing settings, if required.
- Slotted ALOHA: slot duration or equivalent slot configuration.

Each protocol owner must document the exact fields, types, units, and validation rules for its settings.

### 4.5 Configuration Validation

Configuration validation must reject:

- Missing required fields.
- Unsupported protocol or traffic model.
- Invalid types.
- Boolean values supplied as numeric values.
- Non-positive node count, simulation duration, data rate, or frame size.
- Negative warm-up duration, propagation delay, or retry limit.
- Warm-up duration greater than or equal to simulation duration.
- Missing model-specific traffic fields.
- Inconsistent `is_saturated` and `traffic.model`.
- Missing required protocol-specific settings.

## 5. Event System Contract

### 5.1 Event Structure

An Event contains:

| Field | Type | Description |
|---|---|---|
| `time_ms` | number | Event simulation time |
| `priority` | integer | Event priority |
| `sequence` | integer | Queue insertion sequence |
| `event_type` | string | Event type |
| `node_id` | integer or null | Related node |
| `frame_id` | string or integer or null | Related frame |
| `payload` | dictionary | Additional event data |

Events are ordered by:

`(time_ms, priority, sequence)`

The sequence number is assigned by Event Queue during insertion. Modules must not assign or modify it.

### 5.2 Event Priority Policy

The following priority policy is proposed for integration:

| Priority | Event types | Purpose |
|---:|---|---|
| 0 | `SIGNAL_ARRIVAL`, `TX_COMPLETE` | Process channel changes first |
| 5 | `COLLISION_DETECTED` | Notify affected transmitting nodes |
| 10 | `FRAME_GENERATE`, `BACKOFF_EXPIRE`, `IFG_COMPLETE` | Process node and traffic events |
| 20 | `TX_START` | Process transmission requests after other same-time events |

Lower numeric values are processed first.

Events with the same time and priority are processed by ascending sequence number.

This policy must be confirmed by Core, Node, and Channel owners. The implementation and integration tests must use one consistent policy.

Under this policy, simultaneous `TX_START` events are resolved deterministically by sequence order. This is a model tie-break rule: it does not claim that two same-time requests are physically simultaneous. If the project requires simultaneous-start collision semantics, the owners must agree on a batch transmission interface before implementing it.

### 5.3 Required Event Types

| Event type | Producer | Consumer / purpose |
|---|---|---|
| `FRAME_GENERATE` | Traffic Source | Core registers a generated frame and delivers it to the target Node |
| `TX_START` | Core | Core asks Node for a transmission attempt |
| `SIGNAL_ARRIVAL` | Channel | Channel processes a signal reaching another node |
| `COLLISION_DETECTED` | Channel | Core notifies the affected Node of collision detection |
| `TX_COMPLETE` | Channel | Channel processes transmission termination/completion |
| `BACKOFF_EXPIRE` | Node | Node becomes eligible to request another attempt |
| `IFG_COMPLETE` | Node | Node completes its inter-frame gap |
| `FRAME_DROP` | Node or Core | Records a final frame drop |

Event producers return EventRequest objects. Core inserts the corresponding events into Event Queue.

### 5.4 Event Dispatch Rules

- Core removes the next event from Event Queue.
- Core updates the current simulation time to the event time.
- Core dispatches the event to the responsible module.
- The receiving module returns EventRequest objects and/or result objects.
- Core validates and schedules returned EventRequest objects.
- Core must not process events at or beyond `t_sim_ms`.

A module must not call Event Queue directly.

## 6. Shared Data Contracts

### 6.1 EventRequest

EventRequest represents an event that a module requests Core to schedule.

Fields:

| Field | Type | Description |
|---|---|---|
| `time_ms` | number | Requested event time |
| `priority` | integer | Event priority |
| `event_type` | string | Event type |
| `node_id` | integer or null | Related node |
| `frame_id` | string or integer or null | Related frame |
| `payload` | dictionary | Additional data |

EventRequest does not contain `sequence`. Event Queue assigns sequence during insertion.

Core must reject an EventRequest with an invalid time, unsupported event type, or event time earlier than the current simulation time.

### 6.2 Frame

Frame is the shared data object representing a generated frame.

Fields:

| Field | Type | Description |
|---|---|---|
| `frame_id` | string or integer | Unique frame identifier |
| `node_id` | integer | Source node |
| `t_gen_ms` | number | Generation time |
| `frame_size_bits` | integer | Frame size in bits |

Core owns the authoritative frame lifecycle record and measurement cohort membership. Node owns MAC-related state for frames in its queue.

### 6.3 TransmissionAttempt

TransmissionAttempt represents one actual transmission attempt.

Fields:

| Field | Type | Description |
|---|---|---|
| `node_id` | integer | Transmitting node |
| `frame_id` | string or integer | Transmitted frame |
| `start_time_ms` | number | Actual transmission start time |
| `frame_size_bits` | integer | Frame size |
| `attempt_number` | integer | 1 for initial attempt, 2 for first retransmission, etc. |

An attempt is counted only when transmission actually starts, not when a transmission request is merely scheduled.

### 6.4 TransmissionResult

TransmissionResult represents the final outcome of one transmission attempt.

Fields:

| Field | Type | Description |
|---|---|---|
| `node_id` | integer | Transmitting node |
| `frame_id` | string or integer | Related frame |
| `attempt_number` | integer | Attempt number |
| `status` | string | `SUCCESS` or `COLLISION` |
| `start_time_ms` | number | Actual start time |
| `end_time_ms` | number | Time the attempt terminates at the sender |
| `collision_time_ms` | number or null | Physical collision time, if applicable |

Channel determines the final result and Core delivers it to Node exactly once through `on_transmission_result`.

### 6.5 MediumState

MediumState represents the medium as observed by a particular node.

Fields:

| Field | Type | Description |
|---|---|---|
| `is_busy` | boolean | Whether the medium is sensed busy by this node |
| `active_transmissions` | list | Transmissions visible to this node at the requested time |

MediumState must reflect propagation delay and node-specific visibility.

### 6.6 ChannelUpdate

ChannelUpdate is returned by Channel methods.

Fields:

| Field | Type | Description |
|---|---|---|
| `event_requests` | list[EventRequest] | Events that Core must schedule |
| `results` | list[TransmissionResult] | Final attempt results for Core to deliver |

ChannelUpdate must not directly modify Event Queue or Node state.

## 7. Node and Traffic Source Interfaces

### 7.1 Node Interface

Node must implement:

`initialize(config, rng)`

Initializes the node using the configuration and RNG instance supplied by Core.

`on_event(event, current_time_ms) -> list[EventRequest]`

Processes a node-related event and returns zero or more EventRequest objects.

`request_transmission(current_time_ms, medium_state) -> TransmissionAttempt | None`

Returns a TransmissionAttempt if the node is permitted to transmit; otherwise returns None.

Core obtains the node-specific MediumState from Channel and passes it to this method. ALOHA protocols may ignore medium sensing where appropriate.

`on_transmission_result(result, current_time_ms) -> list[EventRequest]`

Processes the final result of one attempt and returns any required future events.

`get_state() -> dict`

Returns a representation of the node's current MAC state for debugging or reporting.

### 7.2 Node Protocol Responsibilities

CSMA/CD Node behavior includes:

- Carrier sensing.
- Transmission when permitted.
- Collision response when notified.
- Jam behavior as defined by the agreed model.
- Binary exponential backoff.
- Retry-limit handling.
- Inter-frame gap handling.

Pure ALOHA Node behavior includes transmission without carrier sensing and the protocol's retry behavior.

Slotted ALOHA Node behavior includes transmission aligned to slot boundaries and the protocol's retry behavior.

Core must not implement these protocol-specific decisions.

### 7.3 Collision Notification and Final Result

`COLLISION_DETECTED` and `TransmissionResult(status="COLLISION")` represent different stages:

1. Channel detects a physical collision and emits `COLLISION_DETECTED`.
2. Core dispatches the notification to the affected Node. Node performs the immediate collision response required by its protocol, such as jam behavior.
3. Channel later determines when the attempt terminates and returns one final `TransmissionResult(status="COLLISION")`.
4. Core delivers that final result exactly once through `on_transmission_result`.
5. Node applies retry-limit and backoff logic based on the final result.

A collision notification must not itself increment the final retry/drop counters. The final attempt result is the authoritative accounting event.

If the implementation chooses not to model collision notification separately, the owners must explicitly agree to that simplification and update this contract before implementation.

### 7.4 Traffic Source Interface

Traffic Source must implement the following logical operations:

`initialize(config, rng_by_node)`

Initializes the selected traffic model using RNG instances supplied by Core.

`get_initial_event_requests() -> list[EventRequest]`

Returns the initial frame-generation events required by the selected traffic model.

`on_frame_generate(event, current_time_ms) -> TrafficUpdate`

Processes a frame-generation event and returns the generated Frame and any next EventRequest objects.

`on_frame_finalized(node_id, current_time_ms) -> TrafficUpdate`

Allows SATURATED traffic to provide the next frame when a node's previous frame reaches a final outcome. Non-saturated traffic may return an empty update.

TrafficUpdate contains:

- `frames`: generated Frame objects to deliver to Core.
- `event_requests`: future EventRequest objects to be scheduled by Core.

Core registers each generated frame, assigns or validates its unique frame identifier, determines cohort membership, and delivers the frame to its target Node.

The exact Python class names may be adapted during implementation, but the behavior and ownership rules above must remain unchanged.

## 8. Channel Interface

### 8.1 Initialization

`initialize(config)`

Initializes channel data rate, propagation delay, and internal transmission state.

### 8.2 Starting a Transmission

`start_transmission(attempt, current_time_ms) -> ChannelUpdate`

Registers an actual transmission attempt and returns the events that Channel needs Core to schedule.

Channel is responsible for transmission duration and signal propagation.

### 8.3 Processing a Channel Event

`on_event(event, current_time_ms) -> ChannelUpdate`

Processes a channel-related event, updates active transmissions, detects collisions, and returns any new event requests and final transmission results.

### 8.4 Medium State

`get_medium_state(node_id, current_time_ms) -> MediumState`

Returns the medium state as observed by the specified node at the specified time.

### 8.5 Statistics

`get_statistics() -> dict`

Returns channel-level statistics required for debugging or reporting.

### 8.6 Collision and Termination Semantics

Channel determines the physical collision occurrence and the time at which each affected sender detects it.

The collision notification time and final attempt termination time may differ.

`collision_time_ms` records the modeled physical collision time.

`end_time_ms` records when the attempt terminates at the sender.

Channel must emit one final TransmissionResult for each completed attempt. Core must deliver that result to Node exactly once.

## 9. Simulation Core Interface

### 9.1 Public Entry Point

`run(config) -> dict`

Runs one complete simulation and returns a result dictionary.

### 9.2 Initialization

Core must:

1. Validate configuration.
2. Initialize the global simulation clock.
3. Initialize Event Queue.
4. Initialize deterministic RNG instances from `seed`.
5. Initialize Channel.
6. Initialize Nodes.
7. Initialize Traffic Source.
8. Obtain initial EventRequest objects from Traffic Source.
9. Insert initial events into Event Queue.

### 9.3 Main Event Loop

Core repeatedly:

1. Retrieves the next event from Event Queue.
2. Stops if the queue is empty.
3. Stops if the next event has `time_ms >= t_sim_ms`.
4. Updates current simulation time.
5. Dispatches the event to the responsible module.
6. Collects returned EventRequest objects and result objects.
7. Inserts valid EventRequest objects into Event Queue.
8. Updates frame records and counters when authoritative lifecycle events occur.

### 9.4 Transmission Request Flow

When Core processes `TX_START`:

1. Core obtains the node-specific MediumState from Channel.
2. Core calls `Node.request_transmission(current_time_ms, medium_state)`.
3. If Node returns None, no transmission is started.
4. If Node returns a TransmissionAttempt, Core calls `Channel.start_transmission`.
5. Core schedules the EventRequest objects returned in ChannelUpdate.
6. Core records the attempt as started.

### 9.5 Channel Event Flow

When Core processes a channel event:

1. Core calls `Channel.on_event`.
2. Core schedules returned EventRequest objects.
3. Core dispatches collision notifications to the relevant Nodes.
4. Core delivers each final TransmissionResult to its Node exactly once.
5. Core updates authoritative frame and attempt accounting.

### 9.6 Node Event Flow

When Core processes a node event:

1. Core calls the relevant Node's `on_event`.
2. Core schedules the returned EventRequest objects.
3. Core does not allow Node to insert events directly into Event Queue.

### 9.7 Event Scheduling Rules

Core is the only module allowed to insert events into Event Queue.

Core must reject events scheduled in the past.

Events at or beyond `t_sim_ms` are not processed.

Events returned by modules must be validated before insertion.

## 10. Warm-up and Measurement Rules

### 10.1 Warm-up

Events before `t_warmup_ms` are processed normally so the system can reach a representative state.

Frames generated before `t_warmup_ms` are excluded from measurement cohort metrics.

### 10.2 Measurement Cohort

A frame belongs to the measurement cohort if:

`t_warmup_ms <= t_gen_ms < t_sim_ms`

Only cohort frames contribute to frame-based measurement counters and metrics.

### 10.3 Simulation Boundary

At the simulation boundary:

- Events with `time_ms >= t_sim_ms` are not processed.
- Cohort frames that have not reached SUCCESS or DROP are classified as PENDING for the simulation result.
- PENDING is a boundary classification, not a final delivery outcome.

### 10.4 Frame Conservation

For the measurement cohort:

`n_gen = n_success + n_drop + n_pending`

This invariant must hold at the end of every completed simulation.

## 11. Counters and Metrics

### 11.1 Required Counters

| Counter | Meaning |
|---|---|
| `n_gen` | Number of generated cohort frames |
| `n_attempt` | Number of actual transmission attempts started by cohort frames |
| `n_coll` | Number of cohort transmission attempts that experience collision |
| `n_success` | Number of cohort frames successfully delivered |
| `n_retry_total` | Total retransmissions performed by cohort frames |
| `n_drop` | Number of cohort frames reaching a final DROP outcome |
| `n_pending` | Number of cohort frames still unfinished at the simulation boundary |

An initial transmission is attempt 1. A retransmission is any attempt after attempt 1.

`max_retries` is the maximum number of retransmissions after the initial attempt. Therefore:

`maximum_total_attempts = 1 + max_retries`

A collision is counted once per affected transmission attempt, not once per collision notification event.

### 11.2 Measurement Duration

`T_measurement_seconds = (t_sim_ms - t_warmup_ms) / 1000`

### 11.3 Required Metrics

| Metric | Definition |
|---|---|
| `throughput_bps` | Successfully delivered cohort bits divided by measurement duration |
| `normalized_throughput` | `throughput_bps / data_rate_bps` |
| `G_new` | Generated cohort bits divided by `data_rate_bps * measurement_duration_seconds` |
| `G_attempt` | Attempted cohort bits divided by `data_rate_bps * measurement_duration_seconds` |
| `collision_rate_pct` | `n_coll / n_attempt * 100` |
| `avg_delay_ms` | Average generation-to-success delay for successful cohort frames |
| `p95_delay_ms` | 95th percentile generation-to-success delay for successful cohort frames |
| `avg_retries` | Average retry count among cohort frames with final SUCCESS or DROP outcomes |
| `packet_loss_pct` | `n_drop / n_gen * 100` |

For throughput:

`throughput_bps = successful_cohort_bits / T_measurement_seconds`

For normalized throughput:

`normalized_throughput = throughput_bps / data_rate_bps`

For new offered load:

`G_new = generated_cohort_bits / (data_rate_bps * T_measurement_seconds)`

For attempted load:

`G_attempt = attempted_cohort_bits / (data_rate_bps * T_measurement_seconds)`

For average delay, each successful frame's delay is:

`delay_ms = t_success_ms - t_gen_ms`

Average retry count excludes PENDING frames. It includes cohort frames that reached SUCCESS or DROP before the simulation boundary.

`packet_loss_pct` describes the fraction of generated cohort frames dropped by the simulation boundary. It must be described as a simulation drop rate, not as an eventual loss probability.

If a metric's denominator is zero or its input set is empty, return null rather than raising a division error or inventing a value.

## 12. Frame Lifecycle

Each cohort frame must have exactly one boundary status:

| Status | Meaning |
|---|---|
| `SUCCESS` | Frame was successfully delivered before the simulation boundary |
| `DROP_RETRY` | Frame was dropped after exhausting its retry allowance |
| `DROP_QUEUE` | Frame was dropped for a queue-related reason, if queue-drop behavior is implemented |
| `PENDING` | Frame had no final outcome when the simulation boundary was reached |

`PENDING` is assigned by Core when finalizing the simulation result. It is not a final delivery event.

Each frame record must contain at least:

- `frame_id`
- `node_id`
- `t_gen_ms`
- `frame_size_bits`
- `retry_count`
- `status`
- `t_end_ms`
- `delay_ms`

For unsuccessful or pending frames, `delay_ms` may be null if no successful delivery time exists.

Core is the authoritative owner of the final frame status.

## 13. Output Contract

### 13.1 Output Directory

Each simulation run must write outputs to a unique run directory to avoid overwriting another run.

The exact directory naming convention must be agreed by the team.

### 13.2 Required Outputs

Each run must produce:

- A simulation trace log (`.log`).
- A frame-level CSV file.
- A summary JSON file.

### 13.3 CSV Format

The CSV header must be:

`frame_id,node_id,t_gen,retry_count,status,t_end,delay_ms`

There must be one row per measurement cohort frame, including PENDING frames.

### 13.4 JSON Summary

The summary JSON must contain:

- `scenario`: configuration and protocol information.
- `measurement`: warm-up and simulation interval information.
- `counters`: required frame and attempt counters.
- `metrics`: required metrics.
- `outputs`: paths to generated files.

The JSON output must be valid JSON and must not contain NaN or Infinity values. Undefined metrics must be represented as null.

## 14. Error Handling

Core must raise or report clear errors for:

- Invalid configuration.
- Unsupported protocol or traffic model.
- Invalid EventRequest.
- Event scheduled in the past.
- Missing node or frame reference.
- Invalid Channel or Node result.
- Duplicate finalization of a frame.
- Inconsistent frame accounting.
- Output directory or file writing failure.

A module must not silently ignore an invalid interface object.

## 15. Integration and Acceptance Criteria

The integrated simulation is accepted only when the following checks pass:

1. Configuration validation accepts valid configurations.
2. Configuration validation rejects invalid configurations.
3. Event Queue orders events by `(time_ms, priority, sequence)`.
4. Event Queue sequence numbers are unique within a run.
5. Core is the only module inserting events into Event Queue.
6. Events at or beyond `t_sim_ms` are not processed.
7. Events before warm-up are processed but excluded from cohort metrics.
8. Frames generated exactly at warm-up belong to the cohort.
9. Frames generated exactly at simulation end are excluded.
10. Same seed and same configuration produce reproducible results.
11. Different seeds can be used for independent experimental runs.
12. Each transmission attempt is counted only when it actually starts.
13. Collision notifications do not cause duplicate final-result accounting.
14. Each attempt has at most one final TransmissionResult.
15. Frame conservation holds: `n_gen = n_success + n_drop + n_pending`.
16. Pending frames are included in the frame-level CSV.
17. Zero-denominator metrics return null.
18. The three protocols can run through the same Core interface.
19. The three traffic models can be configured and validated.
20. Trace, CSV, and JSON outputs are created and internally consistent.

For experimental evaluation, run at least five independent seeds per scenario unless the course requirements specify otherwise. Report the seeds used.

## 16. Change Management

This document is the proposed shared interface contract.

Before changing a shared data structure, method signature, event type, event priority, or ownership rule:

1. Identify the affected modules.
2. Discuss the change with the affected owners.
3. Update this document.
4. Update the corresponding implementation.
5. Update or add integration tests.
6. Record the change in the project contribution log.

No module should silently change a shared interface without notifying the affected owners.

## 17. Technical References

The implementation and report should cite the technical references selected by the team for:

- Discrete-event simulation.
- CSMA/CD.
- Pure ALOHA.
- Slotted ALOHA.
- Binary exponential backoff.
- Throughput and offered-load definitions.

The report must distinguish assumptions made by this simulation from behavior defined by the referenced standards or literature.

## 18. Team Approval

| Module / Role | Owner | Status |
|---|---|---|
| Simulation Core | Người 1 | Pending |
| Node / MAC Protocol | Người 2 | Pending |
| Channel | Người 3 | Pending |
| Traffic Source / RNG integration | Người 4 | Pending |
| Team review | All members | Pending |

Approval is required from affected module owners before this contract is treated as the final integration specification.
