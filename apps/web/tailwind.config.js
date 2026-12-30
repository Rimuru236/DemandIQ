/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // DemandIQ brand colors
        primary: {
          50: '#f8f6f0',
          100: '#e8e4d4',
          200: '#d4cdb5',
          300: '#bdb18f',
          400: '#a99872',
          500: '#C9A84C', // Gold accent
          600: '#a68a3d',
          700: '#8a7132',
          800: '#6e592a',
          900: '#524222',
        },
        navy: {
          50: '#f3f4f6',
          100: '#e7e9ed',
          200: '#c3c8d4',
          300: '#9fa7bb',
          400: '#6b7a99',
          500: '#4a5a7a',
          600: '#374766',
          700: '#2d3a52',
          800: '#1e2a3e', // Main dark navy
          900: '#141d2b',
          950: '#0d1219',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
