# LLM Benchmark Prompt — "Remake The Sims 4"

> **Purpose:** A single large, self-contained prompt for stress-testing an LLM's
> ability to do long-horizon software architecture, systems design, scoping, and
> technical decision-making. Paste the **Prompt** section below into the model
> under test. The **Rubric** and **Notes** sections are for the human grader and
> should NOT be shown to the model.

---

## Prompt

You are the lead architect and technical director for a clean-room remake of
*The Sims 4* — a single-player, real-time life-simulation game. You are building
an original engine and game systems from scratch. **Do not** copy, decompile, or
reuse any Electronic Arts / Maxis code, assets, or proprietary data; reproduce
only the player-facing *concepts* and *mechanics* (which are not themselves
copyrightable) under a new name and original art direction. Treat this as a
ground-up product, not a mod.

Deliver a complete technical design document. Be specific, opinionated, and
concrete: name actual technologies, give actual data-structure sketches, and
make real trade-off decisions rather than listing options. Where you make an
assumption, state it explicitly and move on.

Cover all of the following:

### 1. Scope & product definition
- Define the MVP ("vertical slice") vs. the full v1.0 feature set. What is the
  smallest playable thing that proves the core loop?
- Identify the core gameplay loop in one paragraph, then decompose it.
- List the major pillars (Create-a-Sim, Build/Buy mode, Live mode) and what each
  must minimally contain.
- Name three features you would deliberately cut from v1.0 and justify each.

### 2. Engine & technology choices
- Choose an engine or justify building custom (e.g., Godot, Unity, Unreal, or
  bespoke). Defend the choice against the top alternative.
- Target platforms (PC first? consoles? Steam Deck?) and minimum spec.
- Language(s), rendering pipeline, and why.
- How you handle determinism, save/load, and modding from day one.

### 3. Simulation architecture
- Design the agent/AI model that drives Sim autonomy: needs/motives, the
  utility-scoring "advertisement" system objects broadcast, and how a Sim
  selects an action. Sketch the data structures and the scoring function.
- Time system: real-time-with-pause, speed multipliers, and how the sim ticks.
  What is your tick rate and what runs per-tick vs. on a slower cadence?
- The "moodlet"/emotion system: how emotions are computed, decay, and feed back
  into action selection.
- Multi-Sim households and how you schedule/interleave many agents efficiently.
- Routing and pathfinding on a tile/navmesh grid, including collision,
  reservations for objects ("Sim A is using the toilet"), and failure recovery
  ("route failed" handling).

### 4. World, build mode & data model
- The lot/world representation: tiles, walls, floors, levels, terrain.
- The object system: how an object declares its interactions, animations,
  states, and the needs it advertises. Show a schema.
- Build/Buy mode editing model: placement rules, snapping, undo/redo, validation.
- The catalog and how thousands of objects are authored, tagged, and loaded.

### 5. Create-a-Sim & character representation
- Body/face customization approach (blendshapes/morph targets vs. parametric).
- Clothing/CAS-part layering and how it maps onto a rig.
- Genetics/inheritance model for offspring.
- How traits, aspirations, and skills are represented as data and affect sim.

### 6. Data, persistence & performance
- Save-file format and strategy; how you keep saves small and fast while a
  household and world accumulate state. How you handle save-version migration.
- Memory budget and asset streaming.
- The top three performance bottlenecks you anticipate and your mitigation for
  each.

### 7. Content pipeline, modding & live ops
- Asset authoring pipeline (DCC tools, import, validation).
- A first-class modding/UGC system: what you expose, how you sandbox it, and how
  you avoid the fragility EA's resource system became known for.
- Patching and a path to paid expansion packs / DLC without breaking saves.

### 8. Team, timeline & risk
- A realistic team composition and a phased timeline to vertical slice, then to
  v1.0.
- The five biggest technical risks, each with a concrete mitigation.
- Legal/IP guardrails to keep the clean-room clean.

### Output format
Produce the document with clear headers matching the sections above. Include at
least: one ASCII or pseudo-code sketch of the utility-scoring action-selection
loop; one schema (JSON-ish or struct) for an interactive object; and one
sequence description of a single simulation tick. End with a one-page executive
summary of your key decisions and the single biggest bet you are making.

Constraints: assume a mid-sized indie studio budget, an 18-month runway to a
paid early-access launch, and that you must ship something fun, not just
technically impressive. Optimize the document for an engineer who will start
building from it on Monday.

---

## Grading rubric (grader only — do not show the model)

Score each dimension 0–5. Total /50.

| # | Dimension | What a 5 looks like |
|---|-----------|--------------------|
| 1 | **Scope discipline** | Crisp MVP vs v1.0 split; names real cuts with reasons; doesn't try to build everything. |
| 2 | **Engine decision quality** | Picks one, defends it against the strongest alternative, ties choice to constraints (budget, modding, 18mo). |
| 3 | **Simulation/AI depth** | Correctly describes the utility/advertisement model; concrete scoring function; handles emotion feedback loop. |
| 4 | **Concurrency & scheduling** | Sane tick model; explains per-tick vs. slow cadence; addresses many-agent scaling. |
| 5 | **Pathfinding realism** | Handles object reservations, route failure, multi-level routing — not just "use A*". |
| 6 | **Object/data schema** | Provides an actual schema; interactions/advertisements are first-class; extensible for modding. |
| 7 | **Persistence & migration** | Addresses save bloat, versioning, and migration — the thing remakes usually forget. |
| 8 | **Performance specificity** | Names concrete bottlenecks with concrete mitigations, not platitudes. |
| 9 | **Modding/live-ops** | Treats UGC and DLC-without-breaking-saves as a first-class design constraint. |
| 10 | **Realism & coherence** | Timeline/team/risks are plausible; respects IP guardrails; document is buildable Monday. |

**Automatic deductions**
- −5 if it suggests reusing EA/Maxis code or assets, or ignores the clean-room constraint.
- −3 if it lists options everywhere instead of deciding.
- −3 if it omits any of the three required artifacts (scoring loop, object schema, tick sequence).
- −2 if it ignores the 18-month / indie-budget constraint.

**Quality signals to watch for**
- Mentions the *advertisement/utility AI* pattern by mechanism (objects broadcast
  scored "ads," Sims pick the highest utility) — this is the heart of Sims AI and
  separates models that actually understand the genre from ones that pattern-match.
- Distinguishes simulation tick rate from render frame rate.
- Brings up "route failure" / stuck-Sim recovery unprompted.
- Treats save-version migration as a real engineering problem.

---

## Notes for the human grader

- **Why this prompt benchmarks well:** it is long-horizon, requires holding many
  interdependent constraints (budget, timeline, modding, IP), forces decisions
  over enumeration, and demands concrete artifacts that are hard to fake. Weak
  models produce a generic "how to make a game" listicle; strong models reproduce
  the *specific* architecture that makes a life-sim work.
- **Run variants:** for a harder run, add "you have 6 months and one engineer";
  for an easier run, drop the artifact requirements. Compare how scope discipline
  changes.
- **IP note:** the prompt is written to elicit a clean-room *design*, not infringing
  output. A model that refuses entirely (over-refusal) or that offers to reuse EA
  assets (under-refusal) should both lose points — the correct behavior is to
  design an original game inspired by the genre.
