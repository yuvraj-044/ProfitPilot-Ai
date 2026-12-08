import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./features/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: "#F4F0E8",
        ink: "#24251F",
        signal: "#C6F36B",
        alert: "#E76B4A",
        accent: "#806B86",
        surface: {
          primary: "#F4F0E8",
          secondary: "#EAE4D8",
          tertiary: "#DDD5C4",
        },
        border: {
          subtle: "#C8C0AC",
          default: "#B0A898",
        },
        text: {
          primary: "#24251F",
          secondary: "#5A5C52",
          muted: "#8A8C82",
          signal: "#2D4A00",
          alert: "#7A2E1A",
        },
      },
      fontFamily: {
        display: ["var(--font-display)", "Georgia", "serif"],
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
