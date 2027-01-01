// Format of JavaScript, SCSS, XML, HTML, JSON and YAML: the one of Odoo
module.exports = {
    plugins: [require.resolve("@prettier/plugin-xml")],
    tabWidth: 4,
    printWidth: 100,
    // A space inside a text shows in a report
    xmlWhitespaceSensitivity: "preserve",
    overrides: [{ files: ["*.yml", "*.yaml"], options: { tabWidth: 2 } }],
};
