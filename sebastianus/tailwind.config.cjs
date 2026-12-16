// Unión de las configuraciones inline de las páginas de WINE³ai (sustituye al CDN de Tailwind en la app).
module.exports = {
  content: ['./www/**/*.html', './www/*.js', './www/libs/*.js', './www/js/*.js'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        wine: { 950: '#1a050b', 900: '#2b0711', 800: '#4c0c1e', 700: '#72122c', 600: '#9b183b', 500: '#be123c', 400: '#e11d48', 100: '#ffe4e6' },
        terroir: { gold: '#d4af37', earth: '#8b5a2b', sand: '#d97706' }
      }
    }
  }
};
