<!-- Adapté de f-labs-io/agent-html-skills v1.4.0 (html-architecture-diagrams), licence MIT : voir ../LICENSE -->

# HTML Architecture & System Diagrams

Architecture diagrams answer the questions that come up most often during incidents and design reviews: what talks to what, who owns what, where does the data live, what fails when X goes down. A good HTML system diagram is the document you open during the incident, not the one you write after.

This skill is more focused than general SVG diagrams — specifically for system-level architecture.

## When to use this skill

- "Diagram our [system, architecture, services, infrastructure]"
- "Show me how X talks to Y"
- "Map our [microservices, dependencies, deployment, data flow]"
- "Document the architecture of Z for the design review"
- "Help an incident responder understand the system"

## Output requirements

Diagram as inline SVG. Include a legend if shapes/colors carry meaning. Save with a name like `<system>-architecture.html` and treat it as a versioned doc — these get opened during incidents, so the date in the footer matters.

## Diagram types

### Microservice map
Boxes for services. Edges for calls between them. Distinguish:
- **Sync calls** (solid arrows) from **async** (dashed arrows)
- **Internal** services from **third-party** (different fill or border)
- **Data ownership** by grouping services around the data store they own

For larger maps (~10+ services), group by domain into bounded zones.

### Deployment topology
Regions, VPCs, availability zones, k8s clusters, queues, caches, databases. Show physical/logical placement, not just service names. Include load balancers and ingress points. Mark single-region from multi-region resources.

### Dependency graph
Directed graph of "what depends on what". For monorepos: package-level. For services: service-level. Layer by depth. Highlight cycles in red — they're usually problems.

### Data flow
The path data takes through the system from ingress to storage. Each transformation/enrichment is a stage. Show queue boundaries clearly — they're often where incidents hide.

### Integration map
For systems that connect to many external services (CRM, payment, analytics, webhooks). The system in the middle, externals around it, edges labeled with what flows.

### Layered architecture
For showing abstraction layers (presentation / application / domain / infrastructure). Horizontal bands. Components inside. Cross-layer calls drawn explicitly.

## Conventions worth borrowing

### Edge styles
- **Solid** = synchronous request/response
- **Dashed** = asynchronous (queue, event)
- **Dotted** = optional / fallback path
- **Thick** = high-traffic / hot path
- **Red** = current incident / known problem area

### Shapes
- **Rectangle** = service or component
- **Cylinder** = data store (DB, blob storage, cache)
- **Hexagon or pill** = queue / topic
- **Cloud** = third-party / external
- **Person icon** = user / actor

### Color coding
Pick a meaning and stick to it across the diagram:
- By domain (auth=blue, billing=green, etc.)
- By criticality (red = tier-0, orange = tier-1, gray = tier-2)
- By owner (which team owns this)

Don't color for decoration. If color isn't conveying info, use neutral fills.

## Zoom levels

Big systems benefit from multi-zoom diagrams in one HTML file:

1. **System map** at the top — high-level zones, no internal detail
2. **Zone deep-dives** below — each zone expanded to show services
3. **Service deep-dives** further below — for the few services worth detailing

Link from the zone in the top map down to its detail section. The reader scrolls to the level they need.

## Annotations

System diagrams benefit from inline notes near specific elements:
- "Single point of failure"
- "Throughput: ~10k req/s"
- "Owned by Platform team"
- "Deprecated, migrating to X"

Use small margin notes connected by thin lines. Don't crowd the diagram itself.

## Anti-patterns

- "Box of arrows" diagrams with no legend. Reader has to guess what each style means.
- Showing only the happy path. Real systems have failure modes — show them.
- Out-of-date diagrams that look authoritative. Date-stamp visibly so readers can judge.
- Exhaustive detail at every zoom level. Pick one zoom per diagram.
- Hiding ownership. The person who owns a service is incident-relevant info.

## Example prompt

> Diagram our payments architecture as an HTML page. Three regions, payment service in each, a global ledger DB in us-east, async events to a fraud service, sync calls to two third-party processors. Show data ownership and mark the single point of failure.

Output: HTML file with an SVG topology showing three regional zones, services per region, the global ledger with explicit single-region marking, dashed lines to fraud service, solid lines to processors, color-coded by criticality, with a legend, last-updated timestamp, and a margin note flagging the global ledger as the SPOF.
