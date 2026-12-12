import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#172334",
        muted: "#718096",
        line: "#e3e8ef",
        teal: "#087f8c",
      },
      boxShadow: { card: "0 4px 18px rgba(25,42,70,.06)" },
    },
  },
  plugins: [],
};

export default config;
