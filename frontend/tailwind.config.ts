import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/app/**/*.{ts,tsx,jsx}",
    "./src/components/**/*.{ts,tsx,jsx}",
    "./src/demo/**/*.{ts,tsx,jsx}",
  ],
  theme: { extend: {} },
  plugins: [],
};
export default config;
