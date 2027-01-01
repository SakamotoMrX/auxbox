// Ask the pinned Claude which slash commands it has and save them for the web menu (see patch-skills.py).
// Runs at every start of the service. Run by hand after adding a skill: node/bin/node refresh-commands.mjs
import fs from 'node:fs';
import os from 'node:os';
import { query } from './ui/node_modules/@anthropic-ai/claude-agent-sdk/sdk.mjs';
const out = new URL('./data/commands.json', import.meta.url).pathname;
async function* idle() { await new Promise((done) => setTimeout(done, 90000)); }
setTimeout(() => { console.error('no answer from Claude, keeping the old list'); process.exit(1); }, 80000);
const q = query({ prompt: idle(), options: {
  cwd: process.env.WORKSPACES_ROOT || os.homedir(), pathToClaudeCodeExecutable: process.env.CLAUDE_CLI_PATH || os.homedir() + '/.local/bin/claude',
  settingSources: ['project', 'user', 'local'], tools: { type: 'preset', preset: 'claude_code' } } });
const info = await q.initializationResult();
const list = info.commands.filter((c) => !c.name.startsWith('__')).map(({ name, description }) => ({ name, description }));
if (!list.length) throw new Error('empty command list');
fs.writeFileSync(out + '.new', JSON.stringify(list));
fs.renameSync(out + '.new', out);
console.log(`${list.length} commands saved`);
if (process.argv[2] === '-v') console.log(JSON.stringify({ agents: info.agents?.map((a) => a.name), models: info.models?.map((m) => m.value), mcp: (await q.mcpServerStatus()).map((m) => `${m.name}:${m.status}`) }));
process.exit(0);
