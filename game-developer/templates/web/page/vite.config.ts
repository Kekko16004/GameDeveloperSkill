import { defineConfig } from "vite"

export default defineConfig({
  base: "./",
  // The page reads the designs, which sit beside it.
  server: { fs: { allow: [".."] } },
  build: { target: "es2022", assetsInlineLimit: 0, chunkSizeWarningLimit: 6000 },
})
