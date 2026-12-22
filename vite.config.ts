/**
 * Build configuration for the TypeScript and Tailwind bundle.
 *
 * The output goes to static/dist/ with hashed names and a manifest.json that
 * the Django `frontend` template tags read. Vite removes types without checking
 * them; `npm run typecheck` does that. See docs/frontend.md.
 */
import { fileURLToPath } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import { defineConfig, type Plugin } from "vite";

/** Repository root, so manifest keys read like "frontend/src/main.ts". */
const root = fileURLToPath(new URL(".", import.meta.url));

/** Loaded as an ordinary script before the page is drawn, so it must stand alone. */
const HEAD_ENTRY = "frontend/src/head.ts";

/** Entry points, by manifest key. Add a page's own entry here. */
const entries: readonly string[] = [
  HEAD_ENTRY,
  "frontend/src/main.ts",
  "frontend/src/styles/main.css",
];

/** Patterns a strict content security policy would block, checked in every built file. */
const forbidden: readonly { readonly pattern: RegExp; readonly reason: string }[] = [
  { pattern: /url\(\s*["']?data:/i, reason: "a data: URL inlined into CSS" },
  { pattern: /\beval\s*\(/, reason: "a call to eval()" },
  { pattern: /\bnew\s+Function\s*\(/, reason: "a call to new Function()" },
];

/** Fails the build on output the pages could not load. */
function checkOutput(): Plugin {
  return {
    name: "check-output",
    apply: "build",
    generateBundle(_options, bundle) {
      for (const output of Object.values(bundle)) {
        const source = output.type === "chunk" ? output.code : output.source;
        for (const { pattern, reason } of forbidden) {
          if (typeof source === "string" && pattern.test(source)) {
            this.error(`${output.fileName} contains ${reason}, which the CSP would block.`);
          }
        }
        if (
          output.type === "chunk" &&
          output.facadeModuleId?.endsWith(HEAD_ENTRY) &&
          output.imports.length + output.exports.length > 0
        ) {
          this.error(`${HEAD_ENTRY} is not loaded as a module, so it cannot import or export.`);
        }
      }
    },
  };
}

export default defineConfig({
  root,
  // Relative URLs keep CSS asset references working under any STATIC_URL.
  base: "./",
  publicDir: false,
  plugins: [tailwindcss(), checkOutput()],
  build: {
    outDir: "static/dist",
    emptyOutDir: true,
    manifest: "manifest.json",
    // Never inline assets as data: URLs, which the CSP would block.
    assetsInlineLimit: 0,
    // The polyfill is injected as extra code; every supported browser has modulepreload.
    modulePreload: { polyfill: false },
    target: "es2022",
    rolldownOptions: {
      input: entries.map((entry) => fileURLToPath(new URL(entry, import.meta.url))),
    },
  },
});
