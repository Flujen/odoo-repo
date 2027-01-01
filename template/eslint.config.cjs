// Errors in JavaScript, with the rules of Odoo that matter most
const js = require("@eslint/js");
const globals = require("globals");

module.exports = [
    js.configs.recommended,
    {
        languageOptions: {
            sourceType: "module",
            globals: { ...globals.browser, odoo: "readonly", luxon: "readonly", $: "readonly" },
        },
        rules: {
            "no-unused-vars": ["error", { args: "none" }],
            "prefer-const": ["error", { destructuring: "all" }],
            curly: "error",
        },
    },
];
