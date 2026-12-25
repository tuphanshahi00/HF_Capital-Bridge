export const C = {
  canvas: "#F3F5F2", olive: "#233022", forest: "#1E4D3B", sage: "#4B8366", mint: "#E7F2EC",
  amber: "#F6EFE2", ink: "#161817", mute: "#5F6B63", line: "#DCE3DD", white: "#FFFFFF",
  danger: "#B3261E", warn: "#8A5A00",
} as const;
export const R = { sm: 10, md: 16, lg: 22, pill: 999 } as const;
export const T = {
  h1: { fontSize: 30, lineHeight: 36, fontWeight: "800" as const, letterSpacing: -0.6, color: C.ink },
  h2: { fontSize: 22, lineHeight: 28, fontWeight: "800" as const, letterSpacing: -0.3, color: C.ink },
  h3: { fontSize: 16, lineHeight: 22, fontWeight: "700" as const, color: C.ink },
  body: { fontSize: 14.5, lineHeight: 21, color: C.ink },
  small: { fontSize: 12.5, lineHeight: 17, color: C.mute },
};
