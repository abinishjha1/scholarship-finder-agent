import { build } from "esbuild";
import { readFileSync, writeFileSync, unlinkSync } from "node:fs";
const read = (p) => readFileSync(p, "utf8");
const font = readFileSync(
  "node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2",
).toString("base64");
const {
  outputFiles: [js],
  metafile,
} = await build({
  entryPoints: ["main.tsx"],
  metafile: true,
  bundle: true,
  minify: true,
  write: false,
  legalComments: "inline",
  target: "es2022",
});
writeFileSync(
  "../dashboard.html",
  `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ScholarScout</title>
<style>@font-face{font-family:Inter;src:url(data:font/woff2;base64,${font});font-weight:100 900}${read("out.css")}</style>
<body><div id="root"></div><!--SAMPLE--><script>${js.text.replaceAll("</script", "<\\/script")}</script></body></html>`,
);
unlinkSync("out.css");

import { existsSync } from "node:fs";
const packages = new Set(["@fontsource-variable/inter"]);
for (let source of Object.keys(metafile.inputs)) {
  if (source.startsWith("node_modules/")) {
    const parts = source.split("node_modules/").pop().split("/");
    packages.add(parts.slice(0, parts[0].startsWith("@") ? 2 : 1).join("/"));
  }
}
const notices = [];
for (const name of [...packages].sort()) {
  const dir = "node_modules/" + name + "/";
  const file = [
    "LICENSE",
    "LICENSE.md",
    "LICENSE.txt",
    "LICENSE-MIT",
    "LICENSE-MIT.txt",
    "LICENSE-MIT.md",
  ].find((x) => existsSync(dir + x));
  notices.push(
    name +
      "\n" +
      (file
        ? read(dir + file).trim()
        : JSON.parse(read(dir + "package.json")).license),
  );
}
writeFileSync(
  "../THIRD_PARTY.txt",
  notices.join("\n\n").replaceAll("\r","").replace(/[ \t]+$/gm, "") + "\n",
);
