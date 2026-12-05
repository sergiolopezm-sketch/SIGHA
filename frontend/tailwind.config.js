/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        uls: {
          navy: "#002447",     // Azul marino institucional profundo ULS
          blue: "#003366",     // Azul institucional ULS clásico
          royal: "#00538a",    // Azul institucional medio
          red: "#c8102e",      // Rojo institucional ULS (sello del escudo)
          redDark: "#9b0d23",  // Rojo oscuro heráldico
          redLight: "#fde8eb", // Fondo suave rojo
          light: "#f0f4f9",    // Fondo claro azulado
          border: "#cbd5e1"
        }
      }
    },
  },
  plugins: [],
}
