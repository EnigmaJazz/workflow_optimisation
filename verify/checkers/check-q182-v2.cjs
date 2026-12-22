// Q182 U1b checks on V2. The full runtime-agent checker is not V2-identity-safe
// (SECTION_9_RUNTIME_AGENT_CHECKER_NOT_RUN), so this entry runs only three of its
// checks on the derived runtime config: the writer-dispatcher allowlist, the
// primary-review family pairs and the retired-agent sweep. The functions are
// read from check-runtime-agents.cjs, so both runtimes use one source.
//
// Usage: check-q182-v2.cjs <runtime-config.json> <fallback-policy> <check-runtime-agents.cjs> [debug-agent-dir]
// Exit 0: pass. Exit 1: policy failures, one stable code per line on stderr.
// Exit 2: an input or a shared function is missing (Q182_V2_INPUT_INVALID).
"use strict"
const fs=require("fs")
const path=require("path")
const vm=require("vm")

const [configPath,fallbackPath,checkerPath,debugDir]=process.argv.slice(2)
function invalid(message) {
  console.error(`   !! Q182_V2_INPUT_INVALID: ${message}`)
  process.exit(2)
}
if (!configPath || !fallbackPath || !checkerPath) invalid("usage: check-q182-v2.cjs <runtime-config.json> <fallback-policy> <check-runtime-agents.cjs> [debug-agent-dir]")

let source, config
try { source=fs.readFileSync(checkerPath,"utf8") } catch (error) { invalid(`checker source unreadable: ${error.message}`) }
try { config=JSON.parse(fs.readFileSync(configPath,"utf8")) } catch (error) { invalid(`runtime config unreadable: ${error.message}`) }
if (!config || typeof config!=="object" || !config.agent || typeof config.agent!=="object") invalid("runtime config has no agent map")
let fallbackText
try { fallbackText=fs.readFileSync(fallbackPath,"utf8") } catch (error) { invalid(`fallback policy unreadable: ${error.message}`) }

// A shared function ends at the first closing brace in column 0, or on its
// own line when it is a one-line function. Brace counting is not used: the
// debug parser holds braces inside strings and regular expressions.
function topLevelFunction(signature) {
  const start=source.indexOf(signature)
  if (start<0) invalid(`shared function missing from the checker: ${signature}`)
  const lineEnd=source.indexOf("\n",start)
  const firstLine=source.slice(start,lineEnd)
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

const shared=[
  ...["stripAnsi","parseDebugAgentStream","show","normalizeModel","modelFamily","wildcardMatch","lastTaskRule",
    "writerDispatcherFailures","primaryReviewFamilyFailures","retiredAgentPresentFailures"].map((name)=>topLevelFunction(`function ${name}(`)),
  ...["pmAgents","coordinatorAgents","WRITER_DISPATCHERS","FRONTEND_LANE","WRITER_DISPATCH_ALLOWLIST","WRITER_REQUIRED_GRANTS","RETIRED_AGENT_NAMES"].map(declaration),
  "({parseDebugAgentStream,writerDispatcherFailures,primaryReviewFamilyFailures,retiredAgentPresentFailures,RETIRED_AGENT_NAMES})",
].join(";\n")
const policy=new vm.Script(shared,{filename:"check-runtime-agents.cjs (shared Q182 functions)"}).runInNewContext({console})

// A missing debug file skips the runtime surface for that agent. An existing
// file that cannot be read or parsed (including no parsed value) is an input
// error: silently skipping a broken probe would hide a runtime surface.
function readDebug(name) {
  if (!debugDir) return undefined
  const debugFile=path.join(debugDir,`${name}.json`)
  // existsSync() hides a file inside a directory that cannot be searched. Only a
  // missing file (ENOENT) skips the probe; any other stat error is an input error.
  try { fs.statSync(debugFile) } catch (error) { if (error.code==="ENOENT") return undefined; invalid(`debug agent stat failed: ${error.message}`) }
  let stream
  try { stream=fs.readFileSync(debugFile,"utf8") } catch (error) { invalid(`debug agent stream unreadable: ${error.message}`) }
  const parsed=policy.parseDebugAgentStream(stream)
  if (parsed===undefined || parsed===null) invalid(`debug agent stream unparsable: ${debugFile}`)
  return parsed
}

// Q90-D1: the orchestrator prompt is an include, so the sweep also reads its file.
// A prompt the sweep cannot read is an input error. An inline prompt stays
// permitted here, because the config surface carries its text.
const surfaces={config:JSON.stringify(config),fallback:fallbackText}
const orchestrator=config.agent["gentle-orchestrator"]
if (orchestrator) {
  const prompt=orchestrator.prompt
  if (typeof prompt!=="string" || !prompt.trim()) invalid("orchestrator prompt is missing or blank")
  if (prompt.includes("{file:")) {
    if (prompt!=="{file:./prompts/gentle-orchestrator/assembled.md}") invalid(`orchestrator prompt include is not the expected include: ${JSON.stringify(prompt.slice(0,120))}`)
    const target="./prompts/gentle-orchestrator/assembled.md"
    try { surfaces.prompt=fs.readFileSync(path.join(path.dirname(configPath),target),"utf8") } catch (error) { invalid(`orchestrator prompt include unreadable: ${error.message}`) }
    if (!surfaces.prompt.trim()) invalid(`orchestrator prompt include is empty: ${target}`)
  }
}

const failures=[
  ...policy.writerDispatcherFailures(config.agent),
  ...policy.primaryReviewFamilyFailures(config.agent,readDebug),
  ...policy.retiredAgentPresentFailures(policy.RETIRED_AGENT_NAMES,surfaces),
]
for (const failure of failures) console.error(`   !! ${failure}`)
if (failures.length) process.exit(1)
console.log("   ok: Q182 writer-dispatcher allowlist, family pairs and retired-agent sweep passed on V2")
