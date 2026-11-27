// 下载 Godot 4.7.2 导出模板（PowerShell/curl 走 schannel 出不去，Node fetch 可以）。
//   node lab/_dl_tpl.mjs
import fs from "node:fs";
import { Readable } from "node:stream";
import { pipeline } from "node:stream/promises";

const URL = "https://github.com/godotengine/godot/releases/download/4.7.2-stable/Godot_v4.7.2-stable_export_templates.tpz";
const OUT = "lab/_templates.tpz";

const res = await fetch(URL, { redirect: "follow" });
if (!res.ok) {
  console.log("HTTP", res.status);
  process.exit(1);
}
const total = Number(res.headers.get("content-length") || 0);
let got = 0;
let lastPct = -5;
const t0 = Date.now();

const out = fs.createWriteStream(OUT);
await pipeline(
  Readable.fromWeb(res.body).pipe(
    new (await import("node:stream")).Transform({
      transform(chunk, _enc, cb) {
        got += chunk.length;
        const pct = total ? Math.floor((got / total) * 100) : 0;
        if (pct - lastPct >= 5) {
          lastPct = pct;
          const mb = (got / 1048576).toFixed(0);
          const sec = (Date.now() - t0) / 1000;
          const rate = (got / 1048576 / Math.max(sec, 1)).toFixed(1);
          console.log(`${pct}% ${mb}MB ${rate}MB/s`);
        }
        cb(null, chunk);
      },
    })
  ),
  out
);
console.log("DONE", OUT, fs.statSync(OUT).size);