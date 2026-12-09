const { readFileSync, writeFileSync } = require("node:fs");
const { tidy } = require("htmltidy2");

const options = {
  inputXml: true,
  charEncoding: "utf8",
  indent: true,
  indentSpaces: 2,
  wrap: 72,
  quiet: true,
  showWarnings: true,
  showErrors: 6,
  forceOutput: false,
};

for (const file of process.argv.slice(2)) {
  const input = readFileSync(file, "utf8");
  tidy(input, options, (error, output) => {
    if (error || !output) {
      console.error(`${file}: ${error || "Tidy produced no output"}`);
      process.exitCode = 1;
    } else if (input !== output) {
      writeFileSync(file, output);
    }
  });
}
