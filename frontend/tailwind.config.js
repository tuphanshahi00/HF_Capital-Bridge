/** Tailwind is scoped to the dashboards: preflight off (the site has its own base styles) and every utility is prefixed with `.cbd`. */
export default {
  content: ["./src/components/AppShell.tsx", "./src/components/dash/**/*.{ts,tsx}", "./src/pages/Dashboard.tsx", "./src/pages/Admin.tsx"],
  important: ".cbd",
  corePlugins: { preflight: false, container: false },
  theme: {
    extend: {
      colors: { canvas: "#F3F5F2", backdrop: "#F3F5F2", line: "#E3E7E3", ink: "#141715", mute: "#5C645F", forest: "#1E4D3B", sage: "#4B8366", mint: "#E7F2EC", charcoal: "#171918" },
      borderRadius: { "4xl": "2rem" },
      transitionTimingFunction: { out: "cubic-bezier(0.22, 1, 0.36, 1)" },
    },
  },
};
