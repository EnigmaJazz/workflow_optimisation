// Q102 R1a checks on V2 for the stage-review primary agent.
// Extracts the shared stage-review predicates from check-runtime-agents.cjs so
// both runtimes share one source of truth.
//
// Usage: check-stage-review-v2.cjs <runtime-config.json> <fallback-policy> <check-runtime-agents.cjs> [debug-agent-dir]
// Exit 0: pass. Exit 1: policy failures, one stable code per line on stderr.
// Exit 2: invalid input or missing shared function (STAGE_REVIEW_V2_INPUT_INVALID).
"use strict"
const fs=require("fs")
const path=require("path")
const vm=require("vm")

const [configPath,fallbackPath,checkerPath,debugDir]=process.argv.slice(2)
function invalid(message) {
  console.error(`   !! STAGE_REVIEW_V2_INPUT_INVALID: ${message}`)
  process.exit(2)
}
if (!configPath || !fallbackPath || !checkerPath) {
  invalid("usage: check-stage-review-v2.cjs <runtime-config.json> <fallback-policy> <check-runtime-agents.cjs> [debug-agent-dir]")
}

let source, config
try { source=fs.readFileSync(checkerPath,"utf8") } catch (error) { invalid(`checker source unreadable: ${error.message}`) }
try { config=JSON.parse(fs.readFileSync(configPath,"utf8")) } catch (error) { invalid(`runtime config unreadable: ${error.message}`) }
if (!config || typeof config!=="object" || !config.agent || typeof config.agent!=="object") invalid("runtime config has no agent map")

let fallbackText, fallback
try {
  fallbackText=fs.readFileSync(fallbackPath,"utf8")
  fallback=JSON.parse(fallbackText)
} catch {}

// A shared function ends at the first closing brace in column 0, or on its own
// line when it is a one-line function.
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
  ...[
    "stripAnsi",
    "parseDebugAgentStream",
    "show",
    "wildcardMatch",
    "permissionRules",
    "permissionActionForValue",
    "lastTaskRule",
    "configEffectivePermission",
    "configEffectiveTaskPermission",
    "configToolEnabled",
    "stageReviewTaskDenyFailures",
    "stageReviewHostStageFailures",
    "stageReviewSurfaceLockdownFailures",
    "stageReviewFallbackAndAstraFailures",
    "stageReviewPositiveControlFailures",
  ].map((name)=>topLevelFunction(`function ${name}(`)),
  ...[
    "STAGE_REVIEW_AGENT",
    "STAGE_REVIEW_ORCHESTRATOR",
    "STAGE_REVIEW_READ_TOOLS",
    "STAGE_REVIEW_DECISION_TOOLS",
    "STAGE_REVIEW_HOST_STAGE_TOOLS",
    "STAGE_REVIEW_ALLOWED_TOOLS",
    "STAGE_REVIEW_FORBIDDEN_TOOLS",
  ].map(declaration),
  "({parseDebugAgentStream,stageReviewTaskDenyFailures,stageReviewHostStageFailures,stageReviewSurfaceLockdownFailures,stageReviewFallbackAndAstraFailures,stageReviewPositiveControlFailures})",
].join(";\n")
const policy=new vm.Script(shared,{filename:"check-runtime-agents.cjs (shared stage-review functions)"}).runInNewContext({console})

const failures=[...policy.stageReviewPositiveControlFailures()]
let runtimeAgents
if (debugDir) {
  let entries=[]
  try {
    entries=fs.readdirSync(debugDir).filter((name)=>name.endsWith(".json")).sort()
  } catch (error) {
    failures.push(`STAGE_REVIEW_RUNTIME_DEBUG_DIR_INVALID: ${error.message}`)
  }
  if (entries.length===0 && !failures.some((f)=>f.startsWith("STAGE_REVIEW_RUNTIME_DEBUG_DIR_INVALID"))) {
    failures.push("STAGE_REVIEW_RUNTIME_DEBUG_DIR_INVALID: no agent JSON files found")
  } else if (entries.length>0) {
    runtimeAgents=[]
    for (const file of entries) {
      let parsed
      try {
        parsed=policy.parseDebugAgentStream(fs.readFileSync(path.join(debugDir,file),"utf8"))
      } catch {}
      if (!parsed) {
        failures.push(`STAGE_REVIEW_RUNTIME_AGENT_UNPARSABLE: ${file}`)
      } else {
        runtimeAgents.push(parsed)
      }
    }
  }
}

failures.push(
  ...policy.stageReviewTaskDenyFailures(config,runtimeAgents),
  ...policy.stageReviewHostStageFailures(config,runtimeAgents),
  ...policy.stageReviewSurfaceLockdownFailures(config,runtimeAgents),
  ...policy.stageReviewFallbackAndAstraFailures(config,fallback,fallbackText,runtimeAgents),
)
for (const failure of failures) console.error(`   !! ${failure}`)
if (failures.length) process.exit(1)
console.log("   ok: Q102 stage-review task denies, host_stage_* scoping, surface lockdown, noFallbackAgents and non-Astra checks passed on V2")
