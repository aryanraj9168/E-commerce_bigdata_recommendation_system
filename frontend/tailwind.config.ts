import type { Config } from 'tailwindcss'

const config: Config = {
  darkMode: 'class',
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        surface: {
          base:      'rgb(7 11 26)',
          DEFAULT:   'rgb(13 20 43)',
          elevated:  'rgb(18 26 54)',
          overlay:   'rgb(24 34 74)',
          highlight: 'rgb(32 45 92)',
        },
        background:  'rgb(var(--background) / <alpha-value>)',
        foreground:  'rgb(var(--foreground) / <alpha-value>)',
        card:        { DEFAULT: 'rgb(var(--card) / <alpha-value>)', foreground: 'rgb(var(--card-foreground) / <alpha-value>)' },
        primary:     { DEFAULT: 'rgb(var(--primary) / <alpha-value>)', foreground: 'rgb(var(--primary-foreground) / <alpha-value>)' },
        secondary:   { DEFAULT: 'rgb(var(--secondary) / <alpha-value>)', foreground: 'rgb(var(--secondary-foreground) / <alpha-value>)' },
        muted:       { DEFAULT: 'rgb(var(--muted) / <alpha-value>)', foreground: 'rgb(var(--muted-foreground) / <alpha-value>)' },
        accent:      { DEFAULT: 'rgb(var(--accent) / <alpha-value>)', foreground: 'rgb(var(--accent-foreground) / <alpha-value>)' },
        destructive: { DEFAULT: 'rgb(var(--destructive) / <alpha-value>)', foreground: 'rgb(var(--destructive-foreground) / <alpha-value>)' },
        border:      'rgb(var(--border) / <alpha-value>)',
        input:       'rgb(var(--input) / <alpha-value>)',
        ring:        'rgb(var(--ring) / <alpha-value>)',
      },
      borderRadius: {
        sm: '8px',
        md: '10px',
        lg: '14px',
        xl: '16px',
        '2xl': '20px',
      },
      fontFamily: {
        sans: [
          'Segoe UI Variable Display',
          'Segoe UI',
          'Inter',
          '-apple-system',
          'BlinkMacSystemFont',
          'Roboto',
          'Helvetica Neue',
          'Arial',
          'sans-serif',
        ],
        mono: [
          'Cascadia Mono',
          'JetBrains Mono',
          'Consolas',
          'SFMono-Regular',
          'ui-monospace',
          'monospace',
        ],
      },
      fontSize: {
        '2xs': ['0.8125rem', { lineHeight: '1.45' }], // 13px
        xs:    ['0.875rem',  { lineHeight: '1.5' }],  // 14px (desktop readable)
        sm:    ['0.9375rem', { lineHeight: '1.55' }], // 15px
        base:  ['1rem',      { lineHeight: '1.6' }],  // 16px
        md:    ['1.0625rem', { lineHeight: '1.55' }], // 17px
        lg:    ['1.2rem',    { lineHeight: '1.45' }], // 19.2px
        xl:    ['1.375rem',  { lineHeight: '1.35' }], // 22px
        '2xl': ['1.6875rem', { lineHeight: '1.28' }], // 27px
        '3xl': ['2.125rem',  { lineHeight: '1.2' }],  // 34px
        '4xl': ['2.625rem',  { lineHeight: '1.15' }], // 42px
        '5xl': ['3.25rem',   { lineHeight: '1.12' }], // 52px
      },
      animation: {
        'fade-up':    'fade-up 0.35s ease-out both',
        'fade-in':    'fade-in 0.3s ease-out both',
        'pulse-live': 'pulse-live 1.8s ease-in-out infinite',
        'shimmer':    'shimmer 1.6s ease-in-out infinite',
      },
      keyframes: {
        'fade-up': {
          from: { opacity: '0', transform: 'translateY(8px)' },
          to:   { opacity: '1', transform: 'translateY(0)' },
        },
        'fade-in': {
          from: { opacity: '0' },
          to:   { opacity: '1' },
        },
        'pulse-live': {
          '0%, 100%': { opacity: '1', transform: 'scale(1)' },
          '50%':      { opacity: '0.5', transform: 'scale(0.85)' },
        },
        shimmer: {
          '0%':   { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
      },
      boxShadow: {
        card:  '0 2px 4px rgba(0,0,0,0.35), 0 12px 28px -12px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.05)',
        panel: '0 14px 40px -10px rgba(0,0,0,0.65), inset 0 1px 0 rgba(255,255,255,0.07)',
        glow:  '0 0 28px rgba(56,189,248,0.16)',
      },
    },
  },
  plugins: [],
}
export default config
