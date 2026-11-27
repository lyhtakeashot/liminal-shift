// 探针：读 TextGenerateSpeech MCP 的 tools/list 输入 schema —— 不消耗生成额度
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const host = process.argv[2] || 'https://cn-beijing.maas.qianwenaiapi.com/api/v1/mcps/TextGenerateSpeech/mcp';

function loadKey() {
  if (process.env.QWEN_MCP_KEY) return process.env.QWEN_MCP_KEY;
  const p = path.join(os.homedir(), '.dsh', '.credentials.yaml');
  const txt = fs.readFileSync(p, 'utf8');
  const m = txt.match(/^\s{2}(?:BAILIAN_API_KEY|QWEN_MCP_KEY):\s*(\S+)/m);
  if (!m) throw new Error('no key');
  return m[1];
}

async function rpc(body) {
  const res = await fetch(host, {
    method: 'POST',
    headers: {
      'content-type': 'application/json',
      accept: 'application/json, text/event-stream',
      authorization: `Bearer ${loadKey()}`,
    },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(120_000),
  });
  const text = await res.text();
  if (res.status !== 200) throw new Error(`HTTP ${res.status}: ${text.slice(0, 400)}`);
  const datas = text.split('\n').filter(l => l.startsWith('data:')).map(l => l.slice(5).trim());
  const json = JSON.parse(datas.length ? datas[datas.length - 1] : text);
  if (json.error) throw new Error(JSON.stringify(json.error));
  return json.result;
}

await rpc({
  jsonrpc: '2.0', id: 1, method: 'initialize',
  params: { protocolVersion: '2024-11-05', capabilities: {}, clientInfo: { name: 'probe', version: '1.0.0' } },
});
const list = await rpc({ jsonrpc: '2.0', id: 2, method: 'tools/list', params: {} });
for (const t of list.tools || []) {
  console.log('TOOL', t.name);
  console.log(JSON.stringify(t.inputSchema, null, 2).slice(0, 3000));
}