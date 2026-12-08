# UI/UX Guidelines

## Design Philosophy: Editorial Industrial Intelligence

ProfitPilot AI rejects generic "AI dashboard" aesthetics (dark mode, neon blues, glowing gradients). Instead, we embrace **Editorial Industrial Intelligence** — a design language inspired by technical documentation, industrial control systems, and editorial layouts. It feels precise, trustworthy, and purposeful.

### Core Principles

| Principle | Application |
|-----------|-------------|
| **Clarity over cleverness** | No mystery meat navigation; every element has a visible label |
| **Data density with breathing room** | High information density; generous whitespace; no wasted pixels |
| **Typography as hierarchy** | Scale, weight, and color create order — not boxes and borders |
| **Signal, not noise** | Color only for meaning (alert, success, AI-generated); never decoration |
| **Trust through transparency** | Show calculations, cite sources, expose uncertainty |

---

## Color System

### Palette

| Token | Hex | RGB | Usage |
|-------|-----|-----|-------|
| `--color-canvas` | `#F4F0E8` | 244, 240, 232 | Primary background; paper-like warmth |
| `--color-ink` | `#24251F` | 36, 37, 31 | Primary text, borders, icons; near-black warmth |
| `--color-signal` | `#C6F36B` | 198, 243, 107 | Primary actions, success states, key highlights, AI-generated badges |
| `--color-alert` | `#E76B4A` | 231, 107, 74 | Warnings, destructive actions, urgency, negative variance |
| `--color-accent` | `#806B86` | 128, 107, 134 | Secondary actions, AI-powered elements, insights, purple accents |

### Semantic Color Mapping

```css
:root {
  /* Backgrounds */
  --bg-primary: var(--color-canvas);
  --bg-secondary: #EAE4D8;  /* Slightly darker for cards */
  --bg-tertiary: #DDD5C4;   /* Input backgrounds, hover states */
  --bg-inverted: var(--color-ink);
  
  /* Text */
  --text-primary: var(--color-ink);
  --text-secondary: #5A5C52;  /* Muted ink */
  --text-muted: #8A8C82;      /* Placeholders, disabled */
  --text-inverted: var(--color-canvas);
  --text-signal: #2D4A00;     /* Dark green for signal text on signal bg */
  --text-alert: #7A2E1A;      /* Dark red for alert text on alert bg */
  
  /* Borders */
  --border-subtle: #C8C0AC;
  --border-default: #B0A898;
  --border-strong: var(--color-ink);
  --border-focus: var(--color-signal);
  --border-error: var(--color-alert);
  
  /* Semantic */
  --color-success: var(--color-signal);
  --color-warning: #F4B942;   /* Amber for warnings */
  --color-error: var(--color-alert);
  --color-info: var(--color-accent);
  --color-ai: var(--color-accent);  /* AI-generated content marker */
}
```

### Dark Mode (Future)

```css
@media (prefers-color-scheme: dark) {
  :root {
    --color-canvas: #1A1A16;
    --color-ink: #F4F0E8;
    --color-signal: #A8D95A;
    --color-alert: #D97A5A;
    --color-accent: #A896AC;
    /* Recalculate all semantic tokens */
  }
}
```

---

## Typography

### Font Stack

| Role | Font | Fallback |
|------|------|----------|
| **Display/Headers** | `Instrument Serif` | Georgia, serif |
| **UI/Body** | `IBM Plex Sans` | system-ui, sans-serif |
| **Code/Data** | `IBM Plex Mono` | ui-monospace, monospace |
| **Numbers/KPIs** | `IBM Plex Sans` (tabular-nums) | — |

### Scale

| Token | Size | Weight | Line Height | Use Case |
|-------|------|--------|-------------|----------|
| `--text-display` | 48px / 3rem | 400 | 1.1 | Page titles, hero numbers |
| `--text-h1` | 32px / 2rem | 500 | 1.2 | Section headers |
| `--text-h2` | 24px / 1.5rem | 500 | 1.3 | Card titles, subsection |
| `--text-h3` | 20px / 1.25rem | 500 | 1.4 | Widget titles |
| `--text-body-lg` | 18px / 1.125rem | 400 | 1.6 | Lead paragraphs |
| `--text-body` | 16px / 1rem | 400 | 1.6 | Default body text |
| `--text-body-sm` | 14px / 0.875rem | 400 | 1.5 | Secondary info, table cells |
| `--text-caption` | 12px / 0.75rem | 400 | 1.4 | Labels, timestamps, footnotes |
| `--text-micro` | 11px / 0.6875rem | 500 | 1.3 | Badges, pill labels |
| `--text-kpi` | 40px / 2.5rem | 600 | 1.0 | Dashboard KPI numbers |
| `--text-kpi-sm` | 28px / 1.75rem | 600 | 1.1 | Card KPI numbers |

### Number Formatting

```css
.kpi-value {
  font-family: 'IBM Plex Sans', system-ui, sans-serif;
  font-variant-numeric: tabular-nums lining-nums;
  font-weight: 600;
}

.data-table td.number {
  font-family: 'IBM Plex Mono', ui-monospace, monospace;
  font-variant-numeric: tabular-nums;
  text-align: right;
}
```

---

## Spacing System

Base unit: **4px** (0.25rem)

| Token | Value | Use Case |
|-------|-------|----------|
| `--space-1` | 4px | Icon-text gaps, tight stacks |
| `--space-2` | 8px | Default component padding |
| `--space-3` | 12px | Form field gaps |
| `--space-4` | 16px | Card padding, section gaps |
| `--space-5` | 20px | Loose component spacing |
| `--space-6` | 24px | Section margins |
| `--space-8` | 32px | Page section separation |
| `--space-10` | 40px | Major layout divisions |
| `--space-12` | 48px | Page margins |

---

## Layout Grid

### Desktop (≥1024px)
- **12-column grid** with 24px gutters
- **Max content width**: 1400px
- **Sidebar**: 280px fixed (collapsible to 72px icon rail)
- **Header**: 64px fixed

### Tablet (768px–1023px)
- **8-column grid** with 16px gutters
- Sidebar becomes bottom sheet / drawer
- Header: 56px

### Mobile (<768px)
- **4-column grid** with 16px gutters
- Single column stacking
- Header: 56px with hamburger menu
- Bottom tab bar for primary navigation

---

## Component Library

### 1. Buttons

```tsx
// Primary - Signal green for main actions
<Button variant="primary">Create Action</Button>

// Secondary - Ink outline
<Button variant="secondary">Cancel</Button>

// Ghost - Text only, for tertiary
<Button variant="ghost">View Details</Button>

// Destructive - Alert red
<Button variant="destructive">Delete</Button>

// AI Action - Accent purple for AI-suggested
<Button variant="ai">Run Simulation</Button>

// Sizes: sm (36px), md (44px), lg (52px)
```

**States**:
- Default: Solid/outline per variant
- Hover: Darken 10% / fill for outline
- Active: Darken 20%
- Focus: 2px `--border-focus` ring, offset 2px
- Disabled: 40% opacity, cursor not-allowed
- Loading: Spinner + "Processing..." text

### 2. KPI Cards

```tsx
<KPICard
  label="Gross Margin"
  value={42.5}
  unit="%"
  trend={{ value: -1.2, period: "MoM" }}
  sparkline={data}
  status="warning"  // "good" | "warning" | "critical" | "neutral"
  onClick={() => navigate('/analytics/margin')}
/>
```

**Visual**:
- Large number (`--text-kpi`) with unit
- Label in `--text-caption` uppercase tracking-wide
- Trend: colored arrow + value (signal/alert)
- Sparklines: single color, no axes, 120px wide
- Status: 4px left border (signal/alert/accent/transparent)

### 3. Data Tables

```tsx
<DataTable
  columns={[
    { key: 'product', header: 'Product', width: '2fr' },
    { key: 'revenue', header: 'Revenue', type: 'currency', align: 'right' },
    { key: 'margin', header: 'Margin %', type: 'percent', align: 'right' },
    { key: 'trend', header: 'Trend', type: 'sparkline' }
  ]}
  rows={data}
  sortable
  filterable
  rowAction={(row) => <ActionMenu items={...} />}
/>
```

**Features**:
- Sticky header
- Horizontal scroll on overflow
- Column resize (desktop)
- Row hover: `--bg-tertiary`
- Selected: `--border-focus` left border
- Pagination: cursor-based, 50 rows default

### 4. Charts (Recharts + Custom Theme)

```tsx
<ChartTheme>
  <LineChart data={series}>
    <XAxis tick={{ fontSize: 12, fill: 'var(--text-muted)' }} />
    <YAxis tick={{ fontSize: 12, fill: 'var(--text-muted)' }} />
    <Tooltip 
      content={<CustomTooltip />} 
      wrapperStyle={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-subtle)' }}
    />
    <Line 
      stroke="var(--color-ink)" 
      strokeWidth={2} 
      dot={false}
      activeDot={{ r: 6, strokeWidth: 2 }}
    />
    <Area 
      type="monotone" 
      stroke="var(--color-signal)" 
      fillOpacity={0.15} 
    />
  </LineChart>
</ChartTheme>
```

**Color Assignments**:
- Primary series: `--color-ink`
- Secondary: `--color-accent`
- Success/positive: `--color-signal`
- Negative/alert: `--color-alert`
- AI-projected: `--color-accent` with dash array
- Confidence bands: `--color-accent` at 15% opacity

### 5. Forms

```tsx
<FormField label="Discount Threshold" required>
  <Input
    type="number"
    step="0.1"
    min="0"
    max="100"
    placeholder="20"
    suffix="%"
    error={errors.discount_threshold}
  />
  <HelperText>Transactions above this % flagged as leakage</HelperText>
</FormField>
```

**Input States**:
- Default: `--bg-secondary` bg, `--border-default` border
- Focus: `--border-focus` ring, `--bg-primary` bg
- Error: `--border-error` border, `--color-error` text
- Disabled: `--bg-tertiary` bg, `--text-muted` text

### 6. Tabs

```tsx
<Tabs defaultValue="overview" className="border-b border-[var(--border-subtle)]">
  <TabsList>
    <TabsTrigger value="overview">Overview</TabsTrigger>
    <TabsTrigger value="customers">Customers</TabsTrigger>
    <TabsTrigger value="inventory">Inventory</TabsTrigger>
  </TabsList>
  <TabsContent value="overview">...</TabsContent>
</Tabs>
```

**Style**: Underline indicator in `--color-signal`, 3px height

### 7. Tooltips & Popovers

- **Tooltip**: 12px text, `--bg-inverted` bg, `--text-inverted` text, 8px padding, 6px arrow
- **Popover**: `--bg-secondary` bg, `--border-default` border, 12px padding, `--shadow-md`

### 8. Badges & Pills

```tsx
<Badge variant="status" status="warning">At Risk</Badge>
<Badge variant="ai">AI Generated</Badge>
<Badge variant="priority" priority={0}>P0</Badge>
```

| Variant | Background | Text | Border |
|---------|------------|------|--------|
| `status:good` | `--color-signal` @ 15% | `--text-signal` | — |
| `status:warning` | `--color-warning` @ 15% | `#7A5A00` | — |
| `status:critical` | `--color-alert` @ 15% | `--text-alert` | — |
| `ai` | `--color-accent` @ 15% | `#4A3A50` | 1px `--color-accent` |
| `priority:0` | `--color-alert` | `--text-inverted` | — |
| `priority:1` | `--color-warning` | `--text-inverted` | — |
| `priority:2` | `--color-accent` | `--text-inverted` | — |
| `priority:3` | `--border-subtle` | `--text-secondary` | — |

### 9. AI Copilot Chat

```tsx
<ChatInterface>
  <MessageList>
    <Message role="assistant" variant="structured">
      <Finding>Margin dropped 3.2pp...</Finding>
      <EvidenceList>
        <Evidence citation="cit_1">KPI Query: Margin 39.3% vs 42.5%</Evidence>
      </EvidenceList>
      <ActionButtons>
        <Button variant="ai" size="sm">Create Action: Negotiate with SUP-02</Button>
      </ActionButtons>
    </Message>
  </MessageList>
  <Composer
    placeholder="Ask about revenue, customers, inventory..."
    suggestions={[
      "Show me top margin leaks",
      "Forecast Q1 revenue",
      "Which customers might churn?"
    ]}
  />
</ChatInterface>
```

**Message Variants**:
- `text`: Simple markdown
- `structured`: Finding + Evidence + Actions (as above)
- `chart`: Embedded chart with "Open in dashboard" link
- `table`: Embedded sortable table

**Citations**: Inline superscript `[¹]` linking to Evidence panel

---

## Navigation & Information Architecture

### Primary Navigation (Desktop Sidebar)

```
ProfitPilot AI
├── Dashboard (Home)
├── Analytics
│   ├── Performance
│   ├── Revenue Leakage
│   ├── Customers
│   ├── Inventory
│   ├── Workforce
│   └── Forecasting
├── AI Copilot
├── Action Centre
├── Growth Simulator
├── Data Management
│   ├── Upload
│   ├── Datasets
│   └── Quality Reports
└── Settings (Workspace)
```

### Mobile Navigation (Bottom Tab Bar)

| Tab | Icon | Screen |
|-----|------|--------|
| Home | 📊 | Dashboard |
| Insights | 💡 | AI Copilot |
| Actions | ✅ | Action Centre |
| Simulator | 📈 | Growth Simulator |
| More | ⋮ | Drawer: Analytics, Data, Settings |

---

## Responsive Breakpoints

```css
/* Tailwind config */
screens: {
  'xs': '480px',
  'sm': '640px',
  'md': '768px',
  'lg': '1024px',
  'xl': '1280px',
  '2xl': '1440px',
}
```

### Component Adaptation

| Component | Desktop | Tablet | Mobile |
|-----------|---------|--------|--------|
| KPI Grid | 4-5 columns | 2-3 columns | 1 column (stack) |
| Data Table | Full columns | Horizontal scroll | Card list view |
| Sidebar | Fixed 280px | Drawer | Bottom sheet |
| Charts | 800px+ wide | 600px wide | 100% width, simplified |
| Chat | Side panel (400px) | Modal | Full screen |

---

## Accessibility (WCAG 2.1 AA)

### Color Contrast

| Combination | Ratio | Status |
|-------------|-------|--------|
| `--text-primary` on `--bg-primary` | 12.1:1 | ✅ AAA |
| `--text-secondary` on `--bg-primary` | 6.8:1 | ✅ AA |
| `--color-signal` on `--bg-primary` | 3.2:1 | ⚠️ Large text only |
| `--color-alert` on `--bg-primary` | 4.8:1 | ✅ AA |
| `--text-inverted` on `--color-ink` | 12.1:1 | ✅ AAA |

**Fix for Signal**: Use `--text-signal` (`#2D4A00`) on `--color-signal` for 7.1:1

### Keyboard Navigation

- All interactive elements: `tabindex=0` or native
- Focus visible: 2px `--border-focus` ring, offset 2px
- Skip link: "Skip to main content" (first tab stop)
- Modal trap: Focus trapped until close
- Chat: `Enter` to send, `Shift+Enter` for newline

### Screen Readers

- Semantic HTML: `<main>`, `<nav>`, `<section>`, `<article>`
- ARIA labels on icon-only buttons
- Live regions for chat messages (`aria-live="polite"`)
- Tables: `<caption>`, `<th scope="col">`, `role="grid"`
- Charts: `role="img"` with `aria-label` summary

### Reduced Motion

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
```

---

## Animation & Motion

### Timing Functions

| Token | Cubic-Bezier | Use Case |
|-------|--------------|----------|
| `--ease-standard` | `cubic-bezier(0.4, 0, 0.2, 1)` | Default, most transitions |
| `--ease-emphasized` | `cubic-bezier(0.4, 0, 0.6, 1)` | Enter/exit, modals |
| `--ease-decelerated` | `cubic-bezier(0, 0, 0.2, 1)` | Hover, focus |
| `--ease-accelerated` | `cubic-bezier(0.4, 0, 1, 1)` | Exit, dismiss |

### Durations

| Token | Value | Use Case |
|-------|-------|----------|
| `--duration-instant` | 50ms | Color changes, hover |
| `--duration-fast` | 150ms | Tooltip, dropdown |
| `--duration-normal` | 250ms | Modal, panel, tab switch |
| `--duration-slow` | 400ms | Page transitions, complex enter |

### Key Animations

```css
/* Staggered list enter */
@keyframes stagger-enter {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

.list-item:nth-child(n) { animation-delay: calc(n * 50ms); }

/* KPI number count-up */
@keyframes count-up {
  from { opacity: 0; transform: scale(0.95); }
  to { opacity: 1; transform: scale(1); }
}

/* Chart line draw */
@keyframes line-draw {
  from { stroke-dashoffset: 1000; }
  to { stroke-dashoffset: 0; }
}
```

---

## Empty States

```tsx
<EmptyState
  icon="📊"
  title="No data yet"
  description="Upload your first dataset to see insights"
  action={<Button variant="primary" onClick={openUpload}>Upload Data</Button>}
/>
```

**Types**:
- **First use**: Illustration + primary CTA
- **No results**: Filter reset link
- **Error**: Retry button + support link
- **Loading**: Skeleton screens matching content structure

---

## Loading States

| Pattern | Component | Implementation |
|---------|-----------|----------------|
| **Page** | Full page | Skeleton grid matching layout |
| **Widget** | KPI card, chart | Shimmer overlay on card |
| **Table** | Data table | Row skeletons (3-5) |
| **Chat** | AI response | Typing indicator (3 dots) |
| **Action** | Button | Spinner + disabled |

**Skeleton Colors**: `--bg-tertiary` base, `--bg-secondary` highlight, animated shimmer

---

## Iconography

- **Library**: Lucide React (consistent 24x24 stroke-based)
- **Weight**: 2px stroke
- **Sizing**: 16px (inline), 20px (button), 24px (standalone), 32px (feature)
- **Color**: Inherits `currentColor` (matches text)

---

## Data Visualization Standards

### Chart Types by Data

| Data | Primary Chart | Alternative |
|------|---------------|-------------|
| Time series | Line / Area | Bar (if <12 periods) |
| Part-to-whole | Treemap | Donut (≤5 segments) |
| Comparison | Horizontal bar | Grouped bar |
| Distribution | Histogram | Box plot |
| Correlation | Scatter | Heatmap |
| Ranking | Sorted bar | Table with bars |
| KPI trend | Sparkline | Mini line |

### Chart Anatomy

```
┌─────────────────────────────────────┐
│ Title (H3)                    [⋮]  │  ← Actions menu
│ Subtitle (caption)                │
├─────────────────────────────────────┤
│                                     │
│        CHART AREA                   │  ← No chart junk
│   (no axes by default)              │
│                                     │
├─────────────────────────────────────┤
│  Source: Sales data • Updated 2h ago │  ← Footnote
└─────────────────────────────────────┘
```

### Tooltip Standard

```tsx
<TooltipContent>
  <div className="flex items-baseline gap-2">
    <span className="font-mono text-lg font-semibold">{formattedValue}</span>
    <span className="text-muted">{unit}</span>
  </div>
  <p className="text-caption text-muted mt-1">{seriesName}</p>
  <p className="text-micro text-muted">{formattedDate}</p>
</TooltipContent>
```

---

## Internationalization (i18n) Ready

- All strings in `messages/` JSON files
- Number formatting: `Intl.NumberFormat(locale, { notation: 'compact' })`
- Date formatting: `Intl.DateTimeFormat(locale, { month: 'short', year: 'numeric' })`
- Currency: `Intl.NumberFormat(locale, { style: 'currency', currency: 'USD' })`
- RTL support: Logical properties (`margin-inline-start`, `padding-inline-end`)

---

## Design Tokens (Tailwind Config)

```js
// tailwind.config.ts
export default {
  theme: {
    extend: {
      colors: {
        canvas: '#F4F0E8',
        ink: '#24251F',
        signal: '#C6F36B',
        alert: '#E76B4A',
        accent: '#806B86',
        // Semantic aliases
        primary: { DEFAULT: 'var(--color-signal)', foreground: 'var(--text-signal)' },
        secondary: { DEFAULT: 'var(--color-ink)', foreground: 'var(--text-inverted)' },
        destructive: { DEFAULT: 'var(--color-alert)', foreground: 'var(--text-inverted)' },
        accent: { DEFAULT: 'var(--color-accent)', foreground: 'var(--text-inverted)' },
        muted: { DEFAULT: 'var(--bg-tertiary)', foreground: 'var(--text-muted)' },
      },
      fontFamily: {
        display: ['Instrument Serif', 'Georgia', 'serif'],
        sans: ['IBM Plex Sans', 'system-ui', 'sans-serif'],
        mono: ['IBM Plex Mono', 'ui-monospace', 'monospace'],
      },
      fontSize: {
        'display': ['3rem', { lineHeight: '1.1', letterSpacing: '-0.02em' }],
        'h1': ['2rem', { lineHeight: '1.2' }],
        'h2': ['1.5rem', { lineHeight: '1.3' }],
        'h3': ['1.25rem', { lineHeight: '1.4' }],
        'body-lg': ['1.125rem', { lineHeight: '1.6' }],
        'body': ['1rem', { lineHeight: '1.6' }],
        'body-sm': ['0.875rem', { lineHeight: '1.5' }],
        'caption': ['0.75rem', { lineHeight: '1.4' }],
        'micro': ['0.6875rem', { lineHeight: '1.3' }],
        'kpi': ['2.5rem', { lineHeight: '1', fontWeight: '600' }],
        'kpi-sm': ['1.75rem', { lineHeight: '1.1', fontWeight: '600' }],
      },
      spacing: {
        '1': '4px', '2': '8px', '3': '12px', '4': '16px',
        '5': '20px', '6': '24px', '8': '32px', '10': '40px', '12': '48px',
      },
      borderRadius: {
        'none': '0',
        'sm': '4px',
        'DEFAULT': '8px',
        'md': '12px',
        'lg': '16px',
        'full': '9999px',
      },
      boxShadow: {
        'subtle': '0 1px 2px rgba(36,37,31,0.04)',
        'sm': '0 1px 3px rgba(36,37,31,0.08)',
        'DEFAULT': '0 4px 12px rgba(36,37,31,0.1)',
        'md': '0 8px 24px rgba(36,37,31,0.12)',
        'lg': '0 16px 48px rgba(36,37,31,0.15)',
      },
      transitionDuration: {
        'instant': '50ms',
        'fast': '150ms',
        'normal': '250ms',
        'slow': '400ms',
      },
      transitionTimingFunction: {
        'standard': 'cubic-bezier(0.4, 0, 0.2, 1)',
        'emphasized': 'cubic-bezier(0.4, 0, 0.6, 1)',
        'decelerated': 'cubic-bezier(0, 0, 0.2, 1)',
        'accelerated': 'cubic-bezier(0.4, 0, 1, 1)',
      },
    },
  },
}
```

---

## Design Review Checklist

Before shipping any UI:

- [ ] Uses only design tokens (no hardcoded colors/spacing)
- [ ] Responsive at all breakpoints (test 375px, 768px, 1024px, 1440px)
- [ ] Keyboard navigable (tab order logical, focus visible)
- [ ] Screen reader tested (NVDA/VoiceOver)
- [ ] Color contrast passes AA (check signal green on canvas)
- [ ] Reduced motion respected
- [ ] Loading states implemented (skeleton preferred over spinner)
- [ ] Empty states handled
- [ ] Error states have recovery actions
- [ ] Numbers use tabular numerals
- [ ] AI-generated content marked with accent badge
- [ ] Citations work (click → scroll to evidence)
