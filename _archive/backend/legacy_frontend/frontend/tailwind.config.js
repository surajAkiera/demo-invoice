/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{js,ts,jsx,tsx}", "./src/components/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        aarama: {
          bg: "#0B0F1A",
          surface: "#121829",
          border: "#1E2A45",
          accent: "#00D4AA",
          warn: "#FF9F43",
          fail: "#FF6B6B",
          blue: "#4A9EFF",
          purple: "#A78BFA",
          text: "#E8EDF5",
          dim: "#7A8BA8",
          muted: "#4A5A78",
        },
      },
      fontFamily: {
        display: ["Outfit", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "monospace"],
      },
    },
  },
  plugins: [],
};
