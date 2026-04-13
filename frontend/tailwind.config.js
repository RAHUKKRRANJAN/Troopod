/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        canvas: '#060816',
        panel: '#0f172a',
        ink: '#dbeafe',
        accentA: '#8b5cf6',
        accentB: '#38bdf8',
      },
      boxShadow: {
        glow: '0 0 25px rgba(56, 189, 248, 0.25)',
      },
      animation: {
        float: 'float 4s ease-in-out infinite',
        pulseSoft: 'pulseSoft 2.5s ease-in-out infinite',
      },
      keyframes: {
        float: {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-8px)' },
        },
        pulseSoft: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '.65' },
        },
      },
    },
  },
  plugins: [],
};
