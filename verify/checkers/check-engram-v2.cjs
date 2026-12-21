// R3 U4 checks on V2 for read-only Engram MCP and agent permissions, and the Q195
// host_codex_review grant, which needs the same effective-permission helpers.
// Extracts shared predicates from check-runtime-agents.cjs so both runtimes share one source of truth.
// Usage: check-engram-v2.cjs <runtime-config.json> <fallback-policy> <check-runtime-agents.cjs> [debug-agent-dir]
// Exit 0: pass. Exit 1: policy failures on stderr. Exit 2: invalid input (ENGRAM_V2_INPUT_INVALID).
"use strict"
const fs=require("fs"), path=require("path"), vm=require("vm")
const [configPath,fallbackPath,checkerPath,debugDir]=process.argv.slice(2)
function invalid(message) { console.error(`   !! ENGRAM_V2_INPUT_INVALID: ${message}`); process.exit(2) }
if (!configPath || !fallbackPath || !checkerPath) {
  invalid("usage: check-engram-v2.cjs <runtime-config.json> <fallback-policy> <check-runtime-agents.cjs> [debug-agent-dir]")
}
let source, config
try { source=fs.readFileSync(checkerPath,"utf8") } catch (error) { invalid(`checker source unreadable: ${error.message}`) }
try { config=JSON.parse(fs.readFileSync(configPath,"utf8")) } catch (error) { invalid(`runtime config unreadable: ${error.message}`) }
if (!config || typeof config!=="object" || !config.agent || typeof config.agent!=="object") invalid("runtime config has no agent map")

function topLevelFunction(signature) {
  const start=source.indexOf(signature)
  if (start<0) invalid(`shared function missing from the checker: ${signature}`)
  const firstLine=source.slice(start,source.indexOf("\n",start))
  if (firstLine.trimEnd().endsWith("}")) return firstLine
  const end=source.indexOf("\n}\n",start)
  if (end<0) invalid(`shared function unterminated: ${signature}`)
  return source.slice(start,end+2)
}
function declaration(name) {
  const start=source.indexOf(`const ${name}=`)
  if (start<0) invalid(`shared declaration missing from the checker: ${name}`)
  return source.slice(start,source.indexOf("\n",start))
}

const fns=["stripAnsi","parseDebugAgentStream","show","wildcardMatch","permissionRules","permissionActionForValue","codexReviewGrantFailures",
  "configEffectivePermission","configToolEnabled","engramCandidateTools","engramMcpFailures",
  "engramCodemodeFailures","engramGlobalDenyFailures","engramReaderSetFailures","engramWriteAllowedFailures"]
const decls=["ENGRAM_EXPECTED_COMMAND","ENGRAM_EXPECTED_DATA_DIR","ENGRAM_READ_TOOLS","ENGRAM_WRITE_TOOLS","ENGRAM_READER_AGENTS"]
const shared=[
  ...fns.map((n)=>topLevelFunction(`function ${n}(`)),
  ...decls.map(declaration),
  "({parseDebugAgentStream,engramMcpFailures,engramCodemodeFailures,engramGlobalDenyFailures,engramReaderSetFailures,engramWriteAllowedFailures,codexReviewGrantFailures})",
].join(";\n")
const policy=new vm.Script(shared,{filename:"check-runtime-agents.cjs (shared engram functions)"}).runInNewContext({console})

const failures=[]
let runtimeAgents
if (debugDir) {
  let entries=[]
  try { entries=fs.readdirSync(debugDir).filter((name)=>name.endsWith(".json")).sort() }
  catch (error) { failures.push(`ENGRAM_RUNTIME_DEBUG_DIR_INVALID: ${error.message}`) }
  if (entries.length===0 && !failures.some((f)=>f.startsWith("ENGRAM_RUNTIME_DEBUG_DIR_INVALID"))) {
    failures.push("ENGRAM_RUNTIME_DEBUG_DIR_INVALID: no agent JSON files found")
  } else if (entries.length>0) {
    runtimeAgents=[]
    for (const file of entries) {
      let parsed
      try { parsed=policy.parseDebugAgentStream(fs.readFileSync(path.join(debugDir,file),"utf8")) } catch {}
      if (!parsed) failures.push(`ENGRAM_RUNTIME_AGENT_UNPARSABLE: ${file}`)
      else runtimeAgents.push(parsed)
    }
  }
}

failures.push(
  ...policy.engramMcpFailures(config),
  ...policy.engramCodemodeFailures(config),
  ...policy.engramGlobalDenyFailures(config),
  ...policy.engramReaderSetFailures(config,runtimeAgents,true),
  ...policy.engramWriteAllowedFailures(config,runtimeAgents),
  ...policy.codexReviewGrantFailures(config,runtimeAgents),
)
for (const failure of failures) console.error(`   !! ${failure}`)
if (failures.length) process.exit(1)
console.log("   ok: R3 read-only Engram MCP, codemode, global denies, reader set and write checks, and the Q195 host_codex_review grant, passed on V2")
