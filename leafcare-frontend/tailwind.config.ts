import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        leaf: { 50: "#f4faf5", 100: "#eaf5ec", 200: "#d3e6d8", 600: "#3fa36b", 700: "#2f8a58", 900: "#1e5c3a" },
      },
    },
  },
  plugins: [],
} satisfies Config;