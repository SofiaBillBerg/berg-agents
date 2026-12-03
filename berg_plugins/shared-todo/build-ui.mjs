/**
 * Build the shared-todo plugin UI as a self-contained ES module.
 *
 * The host loads the output at runtime from
 * /berg-plugins/shared-todo/ui/dist/todo-surface.js (see the `ui:`
 * block in plugin.yaml), so this bundle is the plugin's own artifact —
 * the host never imports plugin source.
 *
 * React, ReactDOM and HeroUI are EXTERNALS mapped onto the host's
 * `window.BergRuntime` rather than bundled. That is what guarantees a
 * single React instance: a plugin bringing its own React copy would
 * break hooks the moment the host rendered it.
 *
 * The bundler is bun's own (the `Bun.build` runtime API plus its
 * plugin lifecycle), so this script must run UNDER bun — `node` has no
 * `Bun` global. package.json wires that as `build:ui`, which the
 * pyproject hatch hook calls as `bun run build:ui`.
 *
 *   bun run build:ui
 */

// The one global this script uses, declared for eslint: the installed
// `globals` package has no `bun` entry (only node and browser), so the
// shared config cannot name it and `Bun` would be a `no-undef` error.
/* global Bun */

import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
// NOTE: this script lives in the PACKAGE ROOT, so `here` is the root.
const pkgRoot = here;

// Namespace the runtime externals resolve into. The host resolves the
// same specifier strings against its RUNTIME_MODULES table (see
// app/runtime/berg-runtime.ts in the webapp), so the mapping below and
// that table must stay in sync.
const RUNTIME_NS = "berg-runtime";

/** Host runtime globals the plugin's bundle resolves against. */
const runtimeGlobals = {
  name: "berg-runtime-globals",
  setup(build) {
    // React itself + the JSX runtime the TSX transform emits.
    build.onResolve({ filter: /^react$/ }, () => ({
      path: "react",
      namespace: RUNTIME_NS}));
    build.onResolve({ filter: /^react\/jsx-runtime$/ }, () => ({
      path: "react/jsx-runtime",
      namespace: RUNTIME_NS}));
    build.onResolve({ filter: /^react\/jsx-dev-runtime$/ }, () => ({
      path: "react/jsx-dev-runtime",
      namespace: RUNTIME_NS}));
    build.onResolve({ filter: /^react-dom$/ }, () => ({
      path: "react-dom",
      namespace: RUNTIME_NS}));
    build.onResolve({ filter: /^react-dom\/client$/ }, () => ({
      path: "react-dom/client",
      namespace: RUNTIME_NS}));
    // Everything else the surface imports (HeroUI, icons, ...).
    // Bun hands the entry point to this catch-all too (kind
    // "entry-point"), so it is skipped explicitly; so is anything the
    // plugin's own source tree resolves relative to itself.
    build.onResolve({ filter: /.*/ }, (args) => {
      if (
        typeof args.kind === "string" &&
        args.kind.startsWith("entry-point")
      ) {
        return null;
      }
      if (!args.path.startsWith(".") && !path.isAbsolute(args.path)) {
        return { path: args.path, namespace: RUNTIME_NS };
      }
      return null;
    });

    // Each external becomes a one-line virtual module that reads the
    // host's copy at runtime. `module.exports` keeps it CommonJS, which
    // is what lets the bundle's ESM named imports (`import { useState }
    // from "react"`) link against it through Bun's CJS→ESM interop.
    build.onLoad({ filter: /.*/, namespace: RUNTIME_NS }, (args) => ({
      contents: `module.exports = window.BergRuntime.require(${JSON.stringify(
        args.path,
      )});`,
      loader: "js"}));
  }};

// NOTE: production mode must be pinned on the INVOCATION
// (`NODE_ENV=production bun ./build-ui.mjs`, see package.json) — bun
// reads NODE_ENV when its transpiler initialises at process start, so
// assigning it here would be too late to matter. Without it bun emits
// the dev JSX runtime (jsxDEV) where esbuild always emitted the
// production one.

// Bun.build reports failure through its result rather than throwing, so
// the logs are flushed and the exit code mirrors esbuild's old behavior.
const result = await Bun.build({
  entrypoints: [path.join(pkgRoot, "ui", "TodoSurface.tsx")],
  outdir: path.join(pkgRoot, "ui", "dist"),
  format: "esm",
  target: "browser",
  // Externals are injected by the plugin above, so nothing from
  // node_modules is duplicated into the plugin bundle.
  plugins: [runtimeGlobals],
  minify: true,
  // "linked" writes a sibling .js.map and the //# sourceMappingURL
  // comment — the same artifact pair esbuild's `sourcemap: true` made.
  sourcemap: "linked",
  // The wheel ships a fixed artifact name (see pyproject's hatch hook),
  // so the entry is named directly instead of after TodoSurface.tsx.
  naming: { entry: "todo-surface.[ext]" }});

if (!result.success) {
  for (const log of result.logs) {
    console.error(log);
  }
  process.exit(1);
}

console.log("built ui/dist/todo-surface.js");
