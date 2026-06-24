# @shadowprompt/client (TypeScript)

Typed fetch client for the [SHADOWPROMPT](https://github.com/zencefilefendi/shadowprompt)
API. Works in the browser and Node 18+.

## Install

```bash
npm install @shadowprompt/client    # once published
```

## Use

```ts
import { Client } from "@shadowprompt/client";

const sp = new Client({ baseUrl: "https://api.shadowprompt.example.com", apiKey: "sp_..." });

const hits = await sp.search("jailbreak protection", 3);
const { answer } = await sp.ask("which models refuse medical advice?");
const shared = await sp.archaeology(4);
```

## Methods

`health` · `search` · `listPrompts` · `prompt` · `similar` · `scan` · `diff` ·
`behavioralDiff` · `archaeology` · `policyMatrix` · `ask` · `intelligence` · `export`

## Build

```bash
cd sdk/typescript && npm install && npm run build   # emits dist/
```
