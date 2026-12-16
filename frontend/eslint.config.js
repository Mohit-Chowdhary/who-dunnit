import js from "@eslint/js";
import a11y from "eslint-plugin-jsx-a11y";
import hooks from "eslint-plugin-react-hooks";
import ts from "typescript-eslint";

export default ts.config(
  { ignores: ["dist", "test-results", "playwright-report", "src/client/_contract.ts"] },
  js.configs.recommended,
  ts.configs.strict,
  hooks.configs.flat.recommended,
  a11y.flatConfigs.strict,
  {
    rules: {
      // Files starting with _ are private to their module. Use the module's index.ts instead.
      "no-restricted-imports": [
        "error",
        {
          patterns: [
            {
              regex: "^(\\.\\./|\\./.+/).*_",
              message: "Import from the module's index.ts instead.",
            },
          ],
        },
      ],
    },
  },
);
