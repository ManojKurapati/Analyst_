import type { Config } from 'tailwindcss'

const config: Config = {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: {
          950: '#0a0b14',
          900: '#11131f',
          800: '#1a1d2e',
          700: '#252a3f',
        },
        accent: {
          DEFAULT: '#6366f1',
          cyan: '#22d3ee',
          orange: '#f97316',
          lime: '#a3e635',
          rose: '#f43f5e',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'monospace'],
      },
    },
  },
  plugins: [],
}

export default config
