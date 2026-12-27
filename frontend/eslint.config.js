import js from "@eslint/js";
import globals from "globals";
import reactHooks from "eslint-plugin-react-hooks";
import tseslint from "typescript-eslint";

export default tseslint.config(
    { ignores: ["build/", "node_modules/", ".react-router/"] },
    js.configs.recommended,
    tseslint.configs.recommended,
    {
        files: ["app/**/*.{ts,tsx}"],
        plugins: { "react-hooks": reactHooks },
        rules: {
            "react-hooks/rules-of-hooks": "error",
            "react-hooks/exhaustive-deps": "warn",
            "@typescript-eslint/no-unused-vars": [
                "error",
                { argsIgnorePattern: "^_" },
            ],
        },
        languageOptions: {
            globals: globals.browser,
        },
    },
    {
        files: ["*.js", "*.ts"],
        languageOptions: {
            globals: globals.node,
        },
    }
);