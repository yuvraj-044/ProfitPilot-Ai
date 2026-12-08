import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./features/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    screens: {
      xs: "480px",
      sm: "640px",
      md: "768px",
      lg: "1024px",
      xl: "1280px",
      "2xl": "1440px",
    },
    extend: {
      colors: {
        canvas: "var(--color-canvas)",
        ink: "var(--color-ink)",
        signal: "var(--color-signal)",
        alert: "var(--color-alert)",
        accent: "var(--color-accent)",
        surface: {
          primary: "var(--bg-primary)",
          elevated: "var(--bg-elevated)",
          secondary: "var(--bg-secondary)",
          tertiary: "var(--bg-tertiary)",
          inverted: "var(--bg-inverted)",
        },
        border: {
          subtle: "var(--border-subtle)",
          default: "var(--border-default)",
          strong: "var(--border-strong)",
        },
        text: {
          primary: "var(--text-primary)",
          secondary: "var(--text-secondary)",
          muted: "var(--text-muted)",
          inverted: "var(--text-inverted)",
          signal: "var(--text-signal)",
          alert: "var(--text-alert)",
          plum: "var(--text-plum)",
          warning: "var(--text-warning)",
        },
      },
      fontFamily: {
        sans: ["var(--font-dm-sans)", "var(--font-manrope)", "system-ui", "sans-serif"],
        heading: ["var(--font-manrope)", "var(--font-dm-sans)", "system-ui", "sans-serif"],
        display: ["var(--font-instrument-serif)", "Georgia", "serif"],
        mono: ["var(--font-ibm-plex-mono)", "ui-monospace", "monospace"],
      },
      borderRadius: {
        none: "0px",
        sm: "var(--radius-sm)",
        DEFAULT: "var(--radius-md)",
        md: "var(--radius-md)",
        lg: "var(--radius-lg)",
        xl: "8px",
        full: "9999px",
      },
      boxShadow: {
        subtle: "var(--shadow-subtle)",
        sm: "var(--shadow-sm)",
        md: "var(--shadow-md)",
      },
      maxWidth: {
        workspace: "1440px",
      },
      zIndex: {
        sticky: "20",
        topbar: "30",
        drawer: "40",
        dropdown: "45",
        modal: "50",
        toast: "60",
      },
    },
  },
  plugins: [],
};

export default config;
