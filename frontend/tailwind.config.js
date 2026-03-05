/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#EBF4FF',
          100: '#C3DAFE',
          200: '#A3BFFA',
          300: '#7F9CF5',
          400: '#667EEA',
          500: '#5A67D8',
          600: '#4C51BF',
          700: '#434190',
          800: '#3C366B',
          900: '#1A365D',
        },
      },
    },
  },
  plugins: [],
};
