# Reference setup

Both project reference directories were absent and have been created as EMPTY placeholders. No Workshop install was linked or modified. Read-only means agent policy, not filesystem ACL enforcement.

Required targets under your actual Steam library:
- steamapps/workshop/content/394360/3350890356 -> project _ref/tfr
- steamapps/workshop/content/394360/3608513517 -> project _ref/lrd

Before linking, verify the targets exist and their descriptor.mod identifies the intended TFR/LRD version. Remove ONLY the verified empty placeholder directory (never recursively delete a populated reference). Then, from the project root, use Windows junctions (replace X:/YourSteamLibrary):

```powershell
New-Item -ItemType Junction -Path "./_ref/tfr" -Target "X:/YourSteamLibrary/steamapps/workshop/content/394360/3350890356"
New-Item -ItemType Junction -Path "./_ref/lrd" -Target "X:/YourSteamLibrary/steamapps/workshop/content/394360/3608513517"
```

Keep both references out of packaged/uploaded mod content. Do not modify Workshop data through these links. Standard C:/Program Files (x86)/Steam, D:/SteamLibrary, E:/SteamLibrary candidate Workshop locations did not produce matching directories in this inspection; this was not a whole-disk search.

## DSH routing status
The web profile currently selects openai-codex/gpt-6.1-sol by default; authorized child routes include gpt-6-astra and deepseek-official/deepseek-flash. Installed DeepSeek catalogs list Flash/Pro, not deepseek-chat. No invented deepseek-chat alias was added.

These are available routes, NOT an automatic classifier or automatic Plan/Build model switch. Current conversation uses GPT Sol. For manual Build, use /model -> DeepSeek -> deepseek-flash; for escalation use /model -> OpenAI Codex -> gpt-6-astra. New DSH sessions can inherit the enabled child-model-selection setting; this older conversation tool schema does not expose provider/model parameters.
