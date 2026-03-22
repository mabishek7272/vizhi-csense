/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                gold: {
                    50: '#fbf8eb',
                    100: '#f5efc8',
                    200: '#ede09b',
                    300: '#e3cc65',
                    400: '#d9b63a',
                    500: '#d4af37', // Classic Gold
                    600: '#b58e28',
                    700: '#916d20',
                    800: '#755620',
                    900: '#614721',
                    950: '#382610',
                },
                obsidian: {
                    50: '#f6f6f6',
                    100: '#e7e7e7',
                    200: '#d1d1d1',
                    300: '#b0b0b0',
                    400: '#888888',
                    500: '#6d6d6d',
                    600: '#5d5d5d',
                    700: '#4f4f4f',
                    800: '#454545',
                    900: '#3d3d3d',
                    950: '#0a0a0a', // Deep Black
                }
            },
            fontFamily: {
                sans: ['Inter', 'sans-serif'],
                display: ['Cinzel', 'serif'], // Luxury font for headers if added
            },
            backdropBlur: {
                xs: '2px',
            }
        },
    },
    plugins: [],
}
