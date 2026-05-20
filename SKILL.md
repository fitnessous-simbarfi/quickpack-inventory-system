---
name: software-dashboard-builder
description: >
  Use this skill whenever the user wants to build, scaffold, design, extend, or debug a
  software dashboard application. Triggers include: any mention of "dashboard", "admin panel",
  "analytics view", "data visualisation", "chart component", "KPI card", "Shopify metrics",
  "ops panel", or requests to generate React components, page layouts, API routes, or
  TypeScript data models for a dashboard context. Also trigger when the user says things like
  "add a new page", "build a widget", "create a table", "hook up the API", "set up the route",
  or "design the layout" — even if they don't say the word "dashboard" explicitly. When in
  doubt, use this skill. It is better to over-trigger than to miss it.
compatibility:
  - React 18+ / Next.js 14+ (App Router)
  - Node.js / Express (REST API backend)
  - TypeScript (strict mode)
  - Tailwind CSS v3+
  - Recharts / Chart.js for data visualisation
---

# Software Dashboard Builder Skill

A full-stack skill for building production-grade dashboard applications:
E-commerce / Shopify analytics, internal ops/admin panels, and data visualisation dashboards.

---

## 1. Project Roles & Responsibilities

When planning, scoping, or reviewing work, apply this role model to assign ownership clearly.

| Role | Owns | Key Decisions |
|---|---|---|
| **Product Owner** | Feature backlog, acceptance criteria, KPI definitions | What gets built and why |
| **Project Manager** | Sprint plan, timelines, blockers, client comms | When things ship |
| **Business Analyst** | Data requirements, user stories, field mapping | What data the dashboard shows |
| **Frontend Developer** | React components, layouts, chart configs, UX | How it looks and feels |
| **Backend Developer** | API routes, auth, business logic, data aggregation | How data reaches the UI |
| **Data Engineer** | DB schema, query optimisation, aggregation pipelines | Where data comes from and how it's shaped |
| **UI/UX Designer** | Design system, component library, wireframes | Visual language and interaction patterns |
| **QA Lead** | Test plans, edge cases, regression, sign-off | Whether it works correctly |
| **DevOps / Infra** | CI/CD, env config, deployment, monitoring | Whether it runs reliably |

> In a lean setup (1–3 people), one person covers multiple roles. Always be explicit about
> which hat you're wearing when making a decision.

---

## 2. Architecture Patterns

### Frontend (Next.js App Router)

```
/app
  /dashboard           → Main shell (sidebar, topbar, auth guard)
  /dashboard/overview  → Summary KPIs + top-level charts
  /dashboard/analytics → Detailed Shopify / e-commerce metrics
  /dashboard/reports   → Exportable client-facing reports
  /dashboard/ops       → Internal ops / admin panel views
  /dashboard/settings  → User preferences, integrations config
/components
  /ui                  → Primitives (Button, Badge, Card, Input)
  /charts              → Recharts wrappers (LineChart, BarChart, etc.)
  /tables              → DataTable with sorting, filtering, pagination
  /layout              → Sidebar, Topbar, PageHeader, EmptyState
  /widgets             → KPICard, TrendIndicator, StatSummary
/lib
  /api                 → Typed API client (fetch wrappers)
  /hooks               → Custom React hooks (useMetrics, useFilters)
  /utils               → formatters, date helpers, number helpers
  /types               → Shared TypeScript interfaces
```

### Backend (Node.js / Express)

```
/src
  /routes              → Express route handlers (one file per domain)
  /controllers         → Business logic separated from routing
  /services            → Data fetching, Shopify API, third-party calls
  /middleware          → Auth, error handling, request validation
  /models              → TypeScript interfaces / Prisma models
  /utils               → Response helpers, logger, config loader
```

---

## 3. Coding Standards

### TypeScript
- Always use **strict mode** (`"strict": true` in tsconfig)
- No `any` — use `unknown` + type guards if the shape is uncertain
- Define shared types in `/lib/types` and import — never inline complex types
- Use `interface` for objects, `type` for unions/primitives

### React Components
- Functional components only — no class components
- One component per file; filename = component name (PascalCase)
- Props must have explicit TypeScript interfaces
- Use `"use client"` only when necessary (default to Server Components in Next.js)

```tsx
// ✅ Good
interface KPICardProps {
  label: string
  value: number | string
  trend?: number
  unit?: string
}

export function KPICard({ label, value, trend, unit }: KPICardProps) { ... }

// ❌ Bad
export function KPICard(props: any) { ... }
```

### Tailwind CSS
- Use Tailwind utility classes — avoid inline styles
- Group classes: layout → spacing → colour → typography → state
- Extract repeated patterns into reusable components, not `@apply`
- Use CSS variables for brand colours; define in `globals.css`

```css
:root {
  --color-primary: #0f172a;
  --color-accent: #6366f1;
  --color-surface: #ffffff;
  --color-muted: #94a3b8;
}
```

### API Routes (Express)
- Always type request body and params with TypeScript interfaces
- Use a shared `sendSuccess` / `sendError` response helper
- Validate inputs at the route level (use `zod` or express-validator)
- Return consistent JSON shapes:

```ts
{ success: true, data: T }         // Success
{ success: false, error: string }  // Failure
```

---

## 4. Dashboard UI Patterns

### KPI Card
- Show: metric label, current value, trend vs prior period (↑↓ with colour), unit
- Use green for positive trend, red for negative, grey for neutral

### Chart Components
- Wrap Recharts in typed components with sensible defaults
- Always handle: loading state, empty state, error state
- Use consistent colour palette from CSS variables
- Include axis labels, tooltips, and legends

### Data Tables
- Support: column sorting, text search, pagination (server-side preferred)
- Show row count and current page
- Empty state: clear message + CTA (e.g. "No orders found — try adjusting filters")

### Filters & Date Ranges
- Standard presets: Today, Last 7 days, Last 30 days, Last 90 days, Custom
- Always apply filters at the API level, not client-side only
- Persist filter state in URL query params (`?from=&to=&status=`)

---

## 5. Feature Planning & Scoping

When given a new feature request, always produce:

1. **Feature Brief** — What it does, who uses it, why it matters
2. **Data Requirements** — What fields/metrics are needed, from which source
3. **UI Breakdown** — List of components to build or extend
4. **API Requirements** — Endpoints needed (method, path, request, response)
5. **Acceptance Criteria** — Bullet list of "done" conditions
6. **Effort Estimate** — S / M / L / XL with rough hours

### Example Scoping Template

```
Feature: Shopify Revenue Overview Chart
Who uses it: E-commerce manager, daily
Why: Track revenue trend at a glance

Data: orders from Shopify API → aggregate by day → last 30 days
UI: LineChart (RevenueChart.tsx), DateRangePicker, TotalRevenueStat
API: GET /api/shopify/revenue?from=&to= → { dates[], totals[], currency }
Done when:
  - Chart renders with real data
  - DateRange filter updates chart
  - Loading + empty + error states handled
  - Mobile responsive
Effort: M (~6–8h)
```

---

## 6. Shopify-Specific Patterns

- Use Shopify Admin REST API or GraphQL Admin API
- Store API credentials in env vars: `SHOPIFY_STORE`, `SHOPIFY_ACCESS_TOKEN`
- Key metrics to surface: Revenue, Orders, AOV, Conversion Rate, Top Products, Abandoned Carts
- Rate limit: 2 req/s REST, 50 cost units/s GraphQL — always handle 429s with retry logic
- Map Shopify `financial_status` → display labels (e.g. `paid` → "Paid", `refunded` → "Refunded")

---

## 7. Output Checklist

Before calling any dashboard feature "done", verify:

- [ ] TypeScript: no `any`, no type errors
- [ ] Loading state rendered (skeleton or spinner)
- [ ] Empty state rendered (message + optional CTA)
- [ ] Error state rendered (user-friendly message, not raw error)
- [ ] Mobile responsive (test at 375px, 768px, 1280px)
- [ ] API route validated and returns consistent JSON shape
- [ ] Filters/params reflected in URL
- [ ] No hardcoded colours — uses CSS variables or Tailwind tokens
- [ ] Component is exported and added to the relevant page

---

## 8. Quick Reference: Common Components to Generate

| Ask | Generate |
|---|---|
| "Add a KPI card" | `KPICard.tsx` with label, value, trend props |
| "Add a chart" | `[Name]Chart.tsx` wrapping Recharts with typed data prop |
| "Add a data table" | `DataTable.tsx` with columns config, sorting, pagination |
| "Add a filter bar" | `FilterBar.tsx` with DateRangePicker + status/category selects |
| "Add an API route" | Express route + controller + typed response |
| "Add a page" | Next.js page with PageHeader, loading.tsx, error.tsx |
| "Add a sidebar link" | Update `Sidebar.tsx` nav config array |
