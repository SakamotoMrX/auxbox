#!/usr/bin/env python3
"""Make the web "/" menu show exactly the commands Claude reports (data/commands.json). Run again after reinstalling the web UI."""
import json, pathlib
p = pathlib.Path(__file__).parent / "ui/node_modules/@cloudcli-ai/cloudcli/dist-server/server/modules/providers/list/claude/claude-skills.provider.js"
s = p.read_text()
if "patch-skills.py" in s: raise SystemExit("already patched")
old = """        return [
            ...(await super.listSkills(options)),
            ...(await this.listPluginSkills(getClaudeHomePath())),
        ];
"""
assert s.count(old) == 1, "the file changed, patch by hand"
s = s.replace(old, """        const found = [
            ...(await super.listSkills(options)),
            ...(await this.listPluginSkills(getClaudeHomePath())),
        ];
        // Local patch (patch-skills.py): Claude's own list decides, the folders above only add details.
        const web = @HERE@;
        try {
            const listFile = path.join(web, 'data/commands.json');
            const byCommand = new Map(found.map((skill) => [skill.command, skill]));
            const project = found.filter((skill) => skill.scope === 'project');
            const reported = JSON.parse(await readFile(listFile, 'utf8')).map(({ name, description }) => byCommand.get(`/${name}`)
                ?? { provider: this.provider, name, description, command: `/${name}`, scope: 'system', sourcePath: '' });
            await refreshWhenOlder(web, listFile);
            return [...new Map([...project, ...reported].map((skill) => [skill.command, skill])).values()];
        }
        catch {
            return found; // No list yet.
        }
""")
s = s.replace("@HERE@", json.dumps(str(pathlib.Path(__file__).resolve().parent)))
s = s.replace("export class ClaudeSkillsProvider", """let refreshing = false;
// Skills were added or the account synced since the list was saved: ask Claude again, for the next time the menu opens.
async function refreshWhenOlder(web, listFile) {
    if (refreshing) return;
    const home = getClaudeHomePath();
    const sources = [path.join(home, 'skills'), path.join(home, 'settings.json')];
    for (const kind of ['skills', 'plugins'])
        for (const account of await listChildDirectories(path.join(home, kind, 'synced'))) sources.push(account);
    const saved = (await stat(listFile)).mtimeMs;
    const times = await Promise.all(sources.map((file) => stat(file).then((info) => info.mtimeMs, () => 0)));
    if (Math.max(...times) <= saved) return;
    refreshing = true;
    execFile(process.execPath, [path.join(web, 'refresh-commands.mjs')], { timeout: 90000 }, () => { setTimeout(() => { refreshing = false; }, 60000).unref(); });
}
export class ClaudeSkillsProvider""", 1)
s = s.replace("import os from 'node:os';", "import { execFile } from 'node:child_process';\nimport os from 'node:os';", 1)
p.write_text(s)
print("patched")
