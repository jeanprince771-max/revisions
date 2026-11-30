<!-- Adapté de f-labs-io/agent-html-skills v1.4.0 (html-erd-explorer), licence MIT : voir ../LICENSE -->

# HTML ERD & Schema Explorer

Database schemas are inherently visual — tables connected by foreign keys, with cardinality and direction. ERDs in markdown are awkward; in dedicated tools they're heavy. An HTML ERD is portable, embeddable in a doc, and click-to-explore.

## When to use this skill

- "Diagram our [schema, data model, database, tables]"
- "Show me how [table X] relates to [table Y]"
- "Document the schema for [feature/service]"
- "Plan the migration from this schema to that one"
- "Explain how a query touches the schema"
- Any time a database structure with ≥3 tables enters the conversation

## Output requirements

Tables rendered as cards/boxes with their columns listed. Foreign key relationships drawn as connecting lines with cardinality markers (1, *, etc.). Click a table to expand or focus.

Include a legend explaining symbols (PK, FK, indices, nullable).

## Core ERD components

### Table card

```
┌─────────────────────────────┐
│ users                       │
├─────────────────────────────┤
│ 🔑 id          uuid         │
│    email       text  unique │
│    created_at  timestamptz  │
│    org_id      uuid → orgs  │
└─────────────────────────────┘
```

Each card shows:
- Table name (header)
- Columns: name, type, key markers (PK/FK), nullability, indices
- Optional: row count estimate, table-level comments

### Relationship lines

- **Solid line** = foreign key
- **Cardinality markers** at each end (1, *, 0..1, 1..*)
- **Crow's-foot notation** preferred over text labels for cardinality
- **Color or style** to distinguish strong (cascading) from weak (set null) relationships

### Conventions

- Tables aligned on a grid; primary tables larger or central
- Foreign keys point in the direction of the reference (child → parent)
- Junction tables in many-to-many relationships drawn smaller, between the two main tables

## Patterns

### Pattern A: Full schema overview

All tables in the schema laid out. Useful for new-team-member onboarding. Group tables by domain (auth, billing, content). Include a sidebar list for navigation.

### Pattern B: Subschema deep-dive

A focused view of 3–8 tables related to one feature. More detail per table (every column shown, types and constraints). Cross-references to tables outside the subschema shown as faded "context" cards.

### Pattern C: Migration before/after

Side-by-side or top-bottom: current schema on one side, target schema on the other. Diff annotations: added tables in green, removed in red, changed in amber. Migration steps listed below.

For complex migrations, support a "show intermediate state" toggle that displays the in-flight schema (e.g., during a column rename with a temporary new column).

### Pattern D: Query path explainer

Take a specific query (or a query pattern), highlight the tables it touches, the joins it makes, and the indexes it uses. Useful for explaining slow queries or for query optimization reviews.

### Pattern E: Data lineage view

Show where data flows between tables — typically for analytics/warehouse schemas. Source tables, transformation steps, materialized views, downstream tables. Direction = data movement.

## Layout strategies

ERDs look bad when auto-laid-out badly. For ≤8 tables, hand-position them. For more, group by domain and lay out by group.

- **Star** — one central table (e.g., `users` or `orders`) surrounded by satellites
- **Flow** — left-to-right by lifecycle (e.g., `cart → orders → invoices → payments`)
- **Layered** — top-to-bottom by abstraction (entities at top, junctions middle, transactional at bottom)

If the layout starts looking like spaghetti, the schema probably is — note it, don't hide it.

## Interaction

For schemas larger than ~10 tables, add interaction:

- **Click a table** to highlight all its relationships, fade everything else
- **Hover an FK column** to draw the line clearly
- **Search box** to find a table by name
- **"Show only tables related to X"** filter to focus on a feature

For migration views:
- **Toggle** between current / target / diff
- **Click a changed column** to see the rationale or migration step

## Anti-patterns

- ERDs that omit column types. Half the value is the types.
- Crossing relationship lines that could be untangled by repositioning. Move the boxes.
- Generic "boxes and lines" with no visual distinction between strong and weak FKs.
- Skipping junction tables in M:N. They exist; show them.
- Migration diagrams that show only the new state. The diff is what's interesting.

## Example prompt

> Document our orders schema as an HTML ERD. Tables: users, orders, order_items, products, payments, refunds. Show columns, types, FKs, and primary keys. Group by domain.

Output: HTML file with six table cards laid out by domain (users in one group, products in another, orders/order_items/payments/refunds as the order-flow group), FKs drawn with crow's-foot cardinality, click-table-to-focus interaction, legend in the corner.
