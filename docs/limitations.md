# Modelling Limitations

## T2 — Real timetable dataset

Source: `[Fall 2026] [UG Time Table w.e.f 07 Sep 2026].xlsx`, worksheet `2K23-EE15`, rows 2–41 (timetable) and 43–59 (course and instructor metadata).

- Scope is seventh-semester 2K23-BEE sections A–D only. Other university timetables and their resource bookings are not included.
- Identical elective entries repeated across the four section grids are counted once. Elective student groups use course-code and group identifiers, e.g. `CS-471:Gp-01`, shared by the corresponding lecture and lab. These are proxies, not verified student rosters. Overlaps between different elective groups, and between an elective and a regular section, cannot be reliably detected from these identifiers. The regular Engineering Project Management sessions retain section A–D identifiers.
- Consecutive identical periods on one day are represented as one session with duration equal to the number of periods. The 13:00 lunch/prayer break is omitted; slot 4 is therefore absent. Valid slots are 0, 1, 2, 3, 5, 6, 7. A multi-period session must occupy consecutive valid slots and cannot span lunch.
- Friday afternoon has different actual clock times; the common grid uses period indices rather than exact minutes. No scheduled Friday afternoon classes occur in this extracted dataset.
- Makeup/library/industrial visit and unspecific FYDP-I periods are not scheduled sessions. Analog IC Design has a listed instructor and lab but no lecture in the selected grids; no missing lecture is invented.
- Lab sessions use the listed course instructor as a proxy for instructional responsibility. Lab-engineer availability is not independently modelled, because the metadata include TBD and non-person labels and the actual supervision arrangements are not known.
- `Control Systems Lab-UG Block` and `Control System Lab-UG Block` are normalized to the latter as an assumed spelling variant of one room. Room type is inferred from the scheduled use (lecture or lab).
- Room capacities and student enrollment sizes are unknown and stored as null. Instructor unavailability is not supplied; the empty mapping indicates no recorded unavailable periods, not confirmed universal availability.
- This is a partial real-world instance, not a complete university-wide resource or student conflict model. Zero modelled conflicts do not establish that all actual scheduling requirements are satisfied.
## AC-3 Constraint Propagation

- Node consistency is applied before arc consistency.
- AC-3 processes arcs between sessions sharing an instructor
  or student group.
- General room conflicts are enforced through Forward Checking,
  not through all-pairs AC-3 propagation.
- Preprocessing mode enforces arc consistency before search.
- MAC mode additionally enforces arc consistency during search.
- Both AC-3 modes use maintained domains and Forward Checking.
- Arc consistency does not guarantee that a complete solution
  exists for a general constraint satisfaction problem.
- AC-3 introduces additional computational overhead and may
  not improve execution time on easy instances.
- Peak domain entries measure logical domain storage, not
  total physical memory consumption.

## Repair and private timetable library

- Repair prioritizes preservation over global soft-penalty minimization and may
  stop after a local solution even if a better extended solution exists.
- Repair handles specified instructor/room closures and explicit rescheduling
  requests; availability constraints must match the modelled periods.
- The comparison is on ten disruptions of one real timetable, not a general
  performance guarantee. Fresh CSP solves feasibility, whereas repair optimizes
  preservation; these objectives differ.
- The local account library uses a SQLite database on one host. Legacy ownerless
  records remain hidden rather than being claimed automatically. Backups are
  portable data, not encrypted files; the recipient of a backup can import it.
- This local academic application is not a production multi-tenant service:
  no centralized identity provider, persistent rate-limiting infrastructure,
  password-recovery system or database encryption is provided. Use only demo
  accounts/passwords and keep the local database out of Git.
