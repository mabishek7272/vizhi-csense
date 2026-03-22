/** @type {import("tailwindcss").Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        obsidian: {
          900: "#0b0c10",
        },
        gold: {
          500: "#d4af37",
          600: "#c5a028",
        }
      }
    },
  },
  plugins: [],
}
