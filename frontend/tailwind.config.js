/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        fauve: {
          DEFAULT: "#B85D19",
          light: "#C66B27",
          dark: "#9A4712",
          deep: "#7A360B",
        },
        beige: {
          fauve: "#E3A869",
          soft: "#EADBC8",
          cream: "#FDF7F0",
        },
        fond: "#F9F6F2",
        blanc: "#FFFDFB",
        encre: {
          DEFAULT: "#2D221B",
          soft: "#6B5749",
        },
      },
      boxShadow: {
        card: "0 1px 3px rgba(45, 34, 27, 0.06), 0 4px 14px rgba(45, 34, 27, 0.04)",
        modal: "0 20px 50px rgba(45, 34, 27, 0.22)",
      },
    },
  },
  plugins: [],
};
