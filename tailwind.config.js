/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        matrix: {
          bg: '#000000',
          'bg-secondary': '#0a0a0a',
          'bg-tertiary': '#111111',
          primary: '#00ff00',
          secondary: '#00cc00',
          muted: '#666666',
          error: '#ff0040',
          warning: '#ffff00',
          'border-primary': '#00ff00',
          'border-error': '#ff0040',
        },
      },
      fontFamily: {
        mono: ['"JetBrains Mono"', '"Fira Code"', 'Consolas', 'monospace'],
      },
      keyframes: {
        'matrix-rain': {
          '0%': { transform: 'translateY(-100vh)', opacity: '0' },
          '10%': { opacity: '1' },
          '90%': { opacity: '1' },
          '100%': { transform: 'translateY(100vh)', opacity: '0' },
        },
        'matrix-glow-pulse': {
          '0%, 100%': { boxShadow: '0 0 10px #00ff00, 0 0 20px rgba(0,255,0,0.4)' },
          '50%': { boxShadow: '0 0 15px #00ff00, 0 0 30px rgba(0,255,0,0.5)' },
        },
        'matrix-flicker': {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.8' },
        },
      },
      animation: {
        'matrix-rain': 'matrix-rain 8s linear infinite',
        'matrix-glow-pulse': 'matrix-glow-pulse 2s ease-in-out infinite',
        'matrix-flicker': 'matrix-flicker 0.15s ease-in-out infinite',
      },
    },
  },
  plugins: [],
}
