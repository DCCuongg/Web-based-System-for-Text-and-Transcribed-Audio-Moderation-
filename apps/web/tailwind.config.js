/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        modguard: {
          surface: '#F4F7FC',
          sidebar: '#EDF2F9',
          primary: '#2563EB',
          primaryHover: '#1D4ED8',
          ink: '#0F172A',
          muted: '#64748B',
        },
      },
      boxShadow: {
        composer: '0 8px 28px -8px rgba(15, 23, 42, 0.10), 0 0 0 1px rgba(148, 163, 184, 0.25)',
        popover: '0 18px 40px -12px rgba(15, 23, 42, 0.18), 0 0 0 1px rgba(148, 163, 184, 0.22)',
      },
    },
  },
  plugins: [],
};
