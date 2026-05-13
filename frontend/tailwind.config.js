/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#08111f",
          900: "#0d1b2a",
          800: "#11253a",
        },
        signal: {
          400: "#00d4b4",
          500: "#0ea5e9",
          600: "#f97316",
        },
        paper: "#f5efe2",
      },
      fontFamily: {
        display: ["Georgia", "serif"],
        sans: ["Segoe UI", "system-ui", "sans-serif"],
      },
      boxShadow: {
        panel: "0 20px 60px rgba(8, 17, 31, 0.28)",
      },
      keyframes: {
        rise: {
          "0%": { opacity: 0, transform: "translateY(24px)" },
          "100%": { opacity: 1, transform: "translateY(0)" },
        },
      },
      animation: {
        rise: "rise 0.6s ease-out forwards",
      },
    },
  },
  plugins: [],
};
