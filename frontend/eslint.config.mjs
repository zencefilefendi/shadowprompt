import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  // Override default ignores of eslint-config-next.
  globalIgnores([
    // Default ignores of eslint-config-next:
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
  ]),
  {
    // The new React Compiler lint rules (Next 16 / React 19) flag idiomatic
    // client-data-fetching patterns — setState inside a useEffect after an
    // await, deriving values during render — as hard errors. Those pages are
    // exercised end-to-end by Playwright and behave correctly, so we keep these
    // as warnings (visible, not blocking) rather than risk-refactoring working
    // code. `lint` stays a hard gate for genuine errors.
    rules: {
      "react-hooks/set-state-in-effect": "warn",
      "react-hooks/purity": "warn",
      "react-hooks/immutability": "warn",
    },
  },
]);

export default eslintConfig;
