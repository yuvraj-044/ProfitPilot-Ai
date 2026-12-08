/**
 * Central Design Token System — Editorial Industrial Intelligence
 * Single source of truth for colors, typography, spacing, radii, shadows,
 * layout geometry, breakpoints, z-index layers, and motion timings.
 */

export const colors = {
  brand: {
    ivory: "#F4F0E8",
    charcoal: "#24251F",
    lime: "#C6F36B",
    coral: "#E76B4A",
    plum: "#806B86",
  },
  surface: {
    canvas: "#F4F0E8",
    elevated: "#FAF8F3",
    secondary: "#EAE4D8",
    tertiary: "#DDD5C4",
    inverted: "#24251F",
  },
  text: {
    primary: "#24251F",
    secondary: "#4B4D44",
    muted: "#5E6056",
    inverted: "#F4F0E8",
    signal: "#233A00",
    alert: "#7A2E1A",
    plum: "#4A3A50",
    warning: "#6E4B00",
  },
  border: {
    subtle: "#CFC7B5",
    default: "#B0A898",
    strong: "#24251F",
    focus: "#24251F",
    error: "#E76B4A",
  },
  semantic: {
    successBg: "rgba(198, 243, 107, 0.28)",
    successBorder: "#7DA83B",
    warningBg: "rgba(244, 185, 66, 0.20)",
    warningBorder: "#D49B27",
    warningSolid: "#F4B942",
    criticalBg: "rgba(231, 107, 74, 0.16)",
    criticalBorder: "#E76B4A",
    infoBg: "rgba(128, 107, 134, 0.15)",
    infoBorder: "#806B86",
    neutralBg: "#EAE4D8",
    neutralBorder: "#B8B09F",
  },
  chart: {
    primary: "#24251F",
    secondary: "#806B86",
    tertiary: "#7DA83B",
    quaternary: "#E76B4A",
    muted: "#5E6056",
    grid: "#DDD5C4",
    axis: "#5E6056",
    tooltipBg: "#FAF8F3",
    strokeContrast: "#F4F0E8",
    palette: ["#24251F", "#806B86", "#7DA83B", "#E76B4A", "#4B4D44", "#B0A898"],
  },
} as const;

export const typography = {
  fonts: {
    sans: "var(--font-dm-sans), var(--font-manrope), system-ui, sans-serif",
    heading: "var(--font-manrope), var(--font-dm-sans), system-ui, sans-serif",
    display: "var(--font-instrument-serif), Georgia, serif",
    mono: "var(--font-ibm-plex-mono), ui-monospace, monospace",
  },
  scale: {
    display: { size: "2.75rem", lineHeight: "1.08", letterSpacing: "-0.025em", weight: 400 },
    pageHeading: { size: "1.875rem", lineHeight: "1.2", letterSpacing: "-0.02em", weight: 600 },
    sectionHeading: { size: "1.25rem", lineHeight: "1.3", letterSpacing: "-0.015em", weight: 600 },
    cardHeading: { size: "1rem", lineHeight: "1.35", letterSpacing: "-0.01em", weight: 600 },
    body: { size: "0.9375rem", lineHeight: "1.6", weight: 400 },
    supporting: { size: "0.8125rem", lineHeight: "1.5", weight: 400 },
    label: { size: "0.6875rem", lineHeight: "1.3", letterSpacing: "0.08em", weight: 600 },
    dataValue: { size: "1.75rem", lineHeight: "1.1", letterSpacing: "-0.02em", weight: 600 },
    tableText: { size: "0.8125rem", lineHeight: "1.45", weight: 400 },
  },
} as const;

export const spacing = {
  0: "0px",
  1: "4px",
  2: "8px",
  3: "12px",
  4: "16px",
  5: "20px",
  6: "24px",
  8: "32px",
  10: "40px",
  12: "48px",
  16: "64px",
} as const;

export const radii = {
  none: "0px",
  sm: "2px",
  md: "4px",
  lg: "6px",
  xl: "8px",
  full: "9999px",
} as const;

export const borders = {
  thin: "1px solid var(--border-subtle)",
  default: "1px solid var(--border-default)",
  strong: "1px solid var(--border-strong)",
} as const;

export const shadows = {
  none: "none",
  subtle: "0 1px 2px rgba(36, 37, 31, 0.04)",
  sm: "0 2px 6px rgba(36, 37, 31, 0.06)",
  md: "0 8px 20px rgba(36, 37, 31, 0.09)",
  lg: "0 16px 36px rgba(36, 37, 31, 0.14)",
} as const;

export const layout = {
  maxContentWidth: "1440px",
  sidebarExpandedWidth: "264px",
  sidebarCollapsedWidth: "72px",
  topbarHeight: "64px",
  mobileHeaderHeight: "56px",
} as const;

export const breakpoints = {
  xs: "480px",
  sm: "640px",
  md: "768px",
  lg: "1024px",
  xl: "1280px",
  "2xl": "1440px",
} as const;

export const motionTokens = {
  durations: {
    instant: 0.05,
    fast: 0.15,
    normal: 0.22,
    slow: 0.35,
  },
  ease: [0.22, 1, 0.36, 1] as const,
} as const;

export const zIndex = {
  base: 0,
  sticky: 20,
  topbar: 30,
  drawer: 40,
  dropdown: 45,
  modal: 50,
  toast: 60,
  tooltip: 70,
} as const;
