/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx,js,jsx}"],
  theme: {
    extend: {
      colors: {
        moss: {
          50: "#f4ffe1",
          100: "#e0ff9f",
          300: "#bbf45b",
          500: "#83c833",
          700: "#49751f",
          900: "#152311",
        },
        carbon: "#070907",
        charcoal: "#111611",
      },
      boxShadow: {
        glow: "0 0 60px rgba(190, 255, 96, 0.22)",
        glass: "0 24px 80px rgba(0, 0, 0, 0.45)",
      },
      fontFamily: {
        display: ["Inter", "ui-sans-serif", "system-ui"],
      },
    },
  },
  plugins: [],
};
