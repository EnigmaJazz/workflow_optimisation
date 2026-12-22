import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock
try:
    from tests.verifier_source import verifier_text
except ImportError:  # run as a script from tests/
    from verifier_source import verifier_text
try:
    from tests.orchestrator_prompt import load_resolved_config
except ImportError:  # run as a script from tests/
    from orchestrator_prompt import load_resolved_config


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "global-config/opencode.json"
VERIFIER_PATH = ROOT / "verify-workflow.sh"
ALLOWED_AGENTS = {"gentle-orchestrator"}
PIPELINE_RUN = "host_review_pipeline_run"
PERSIST = "host_review_persist"
ASSESS = "host_review_assess"
DIFF_READ = "host_review_diff_read"
# Q156: the five native-review correction capture keys. They move from `ask` to
# `allow` for the coordinator and leave the verifier's gated-mutation
# array for an explicit allowed list; the top-level default stays `deny`.
REVIEW_CAPTURE_KEYS = (
    "host_review_capture_result",
    "host_review_capture_unachievable",
    "host_review_capture_correction_plan",
    "host_review_capture_refuter",
    "host_review_capture_validation",
)
REVIEW_CAPTURE_ALLOWED_AGENTS = ("gentle-orchestrator",)
# Q156 binding non-goals: these keys sit in the same permission blocks and must
# keep their observed pre-edit values for the coordinator. Pinned from reads of
# global-config/opencode.json before any edit, never derived from the edited file.
REVIEW_CAPTURE_NON_GOALS = {
    "gentle-orchestrator": {
        "host_git_commit": "ask",
        "host_git_push": "ask",
        "host_sandbox_result_install": "ask",
        "host_review_start": "ask",
        "host_review_materialize": "allow",
        "host_review_persist": "ask",
        "host_review_validate": "ask",
        "host_review_recover": "ask",
        "host_review_acknowledge_approved": "allow",
    },
}
LEAF_DISPATCH_AGENTS = [
    "gentle-ai-worker",
    "gentle-ai-worker-local",
    "explore",
]
HOST_TEST_RUN = "host_test_run"
HOST_PLAN_WRITE = "host_plan_write"
HOST_TOOL_PROMPT_FRAGMENTS = (
    "may draft plan documents through the ask-gated `host_plan_write` fixed tool",
    "plan documents only, never code or configuration",
    "narrowly defined, pre-registered tests through the allow-gated `host_test_run` fixed tool",
    "never arbitrary caller argv, pipes, redirects, or shell",
    "a failed or unavailable test run is evidence, never permission to widen authority",
    "`host_test_run` is not implemented in the current surface and remains inert until the host tool ships",
)
HOST_TOOL_FUNCTION_NAMES = (
    "hostTestRunGlobalDefaultFailures",
    "hostPlanWriteGlobalDefaultFailures",
    "hostTestRunOrchestratorFailures",
    "hostPlanWriteOrchestratorFailures",
    "hostTestRunGrantSweepFailures",
    "hostPlanWriteGrantSweepFailures",
    "hostToolPromptFailures",
    "plannerHandoffFailures",
)


def hardcoded_coordinator_triple_lines(text):
    """Line numbers carrying the retired hard-coded coordinator triple."""
    return [
        number
        for number, line in enumerate(text.splitlines(), 1)
        if '["gentle-orchestrator","pm-odd","pm-systematic"]' in line
    ]


def extract_capture_allowlist(text):
    """Return ``(name, values)`` for the verifier's explicit capture allowed list.

    Q156: the five capture keys leave ``gatedHostMutations`` for a parallel
    ``const <name>=[...]`` declaration (mirroring the ``const
    gatedHostMutations=[`` split the parser tests already use). Exactly one
    declaration whose members are exactly ``REVIEW_CAPTURE_KEYS`` must exist.
    """
    declarations = []
    for match in re.finditer(r"const\s+([A-Za-z_$][\w$]*)=\[([^\[\]]*)\]", text):
        values = re.findall(r'"([^"]+)"', match.group(2))
        if set(values) == set(REVIEW_CAPTURE_KEYS):
            declarations.append((match.group(1), values))
    if not declarations:
        raise AssertionError(
            "missing explicit capture allowed-list declaration containing: "
            + ", ".join(REVIEW_CAPTURE_KEYS)
        )
    if len(declarations) > 1:
        raise AssertionError(
            "capture allowed list must be declared exactly once: "
            + ", ".join(name for name, _ in declarations)
        )
    name, values = declarations[0]
    if len(values) != len(REVIEW_CAPTURE_KEYS) or len(set(values)) != len(values):
        raise AssertionError(
            f"capture allowed list {name} must carry each key exactly once: {values}"
        )
    return name, values


def extract_declaration(text, name):
    """Return the production ``const <name>=...`` declaration line."""
    start = text.index(f"const {name}=")
    end = text.index("\n", start)
    return text[start:end]


def extract_braced_block(text, start_marker):
    """Return the brace-balanced block beginning at ``start_marker``."""
    start = text.index(start_marker)
    brace = text.index("{", start)
    depth = 0
    for index in range(brace, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    raise AssertionError(f"unterminated verifier block: {start_marker}")


# Executed against the extracted production predicate. Every control increments
# the group counter only after its assertion passes, so the printed marker proves
# each mutation ran and was detected. Runtime fixtures are test fixtures, never
# live-runtime evidence.
COVERAGE_CONTROLS_TEMPLATE = r"""
const coverageCounts={2:0,3:0,4:0};
const control=(group,check)=>{check();coverageCounts[group]+=1;};
const leafAgents=__LEAF_AGENTS__;
const familyPairs=[["gentle-ai-worker","gentle-ai-verify-lean"],["gentle-orchestrator","gentle-ai-worker"]];
const familyModel=(family)=>family==="gpt"?"openai/gpt-6.2-sol":family==="deepseek"?"opencode-go/deepseek-v4.1-flash":family==="glm"?"opencode-go/glm-5.3-flash":family==="muse"?"opencode-go/muse-ember-1.1":family==="hy4"?"opencode-go/hy4-flash":"synthetic/no-family";
const independentRuntime={
  "gentle-orchestrator":{model:"opencode-go/deepseek-v4.1-flash"},
  "gentle-ai-worker":{model:"opencode-go/hy4-flash"},
  "gentle-ai-verify-lean":{model:"opencode-go/glm-5.3-flash"},
};
function runPrimaryReviewFamilyLoop(deployedAgents,readDebug){
  const failures=[];
  const fail=(message)=>failures.push(message);
  __FAMILY_LOOP__
  return failures;
}

// Group 2: orchestrator writer-brief pointer (Q182 A2).
for(const [label,mutate] of [
  ["writer-brief-removed",(m)=>{m["gentle-orchestrator"].prompt=m["gentle-orchestrator"].prompt.split("#### Writer unit brief").join("")}],
  ["lean-verifier-removed",(m)=>{m["gentle-orchestrator"].prompt=m["gentle-orchestrator"].prompt.split("`gentle-ai-verify-lean`").join("")}],
  ["orchestrator-prompt-missing",(m)=>{delete m["gentle-orchestrator"].prompt}],
  ["orchestrator-prompt-nonstring",(m)=>{m["gentle-orchestrator"].prompt=42}],
]){
  control(2,()=>{
    const mutated=cloneAgents();
    assert(orchestratorBriefContractFailures(cloneAgents()).length===0,"real orchestrator writer brief rejected");
    mutate(mutated);
    const failures=orchestratorBriefContractFailures(mutated);
    assert(failures.length===1&&failures[0]==="ORCHESTRATOR_BRIEF_CONTRACT_POINTER_MISSING",`${label} control not isolated => ${JSON.stringify(failures)}`);
  });
}
console.log(`coverage-group-2-handoff: ${coverageCounts[2]} controls passed`);

// Group 3: coordinator task graph, self/peer/deep dispatch, leaf dispatch,
// writer-dispatcher allowlist, malformed shapes, and partial globs.
control(3,()=>{assert(coordinatorTaskGraphFailures(agents).length===0,`real coordinator task graph rejected: ${JSON.stringify(coordinatorTaskGraphFailures(agents))}`);});
control(3,()=>{
  const mutated=cloneAgents();
  assert(mutated["gentle-orchestrator"].permission.task["gentle-orchestrator"]!=="allow",`orchestrator self grant already allowed before mutation`);
  mutated["gentle-orchestrator"].permission.task["gentle-orchestrator"]="allow";
  const failures=coordinatorTaskGraphFailures(mutated);
  const expected="COORDINATOR_SELF_OR_DEEP_DISPATCH: gentle-orchestrator.gentle-orchestrator";
  assert(failures.length===1&&failures[0]===expected,`orchestrator self-dispatch control not isolated: ${JSON.stringify(failures)}`);
});
for(const [label,task] of [
  ["absent-map",undefined],
  ["null-map",null],
  ["array-map",[]],
  ["nonobject-string-map","allow"],
]){
  control(3,()=>{
    const mutated=cloneAgents();
    if(task===undefined) delete mutated["gentle-orchestrator"].permission.task;
    else mutated["gentle-orchestrator"].permission.task=task;
    const failures=coordinatorTaskGraphFailures(mutated);
    const expected="ORCHESTRATOR_TASK_MAP_MISSING";
    assert(failures.length===1&&failures[0]===expected,`orchestrator ${label} control not isolated: ${JSON.stringify(failures)}`);
  });
}
for(const leaf of leafAgents){
  control(3,()=>{
    const mutated=cloneAgents();
    mutated[leaf].permission.task={"synthetic-leaf-target":"allow"};
    const failures=coordinatorTaskGraphFailures(mutated);
    const expected=`NON_COORDINATOR_TASK_DISPATCH: ${leaf}`;
    assert(failures.length===1&&failures[0]===expected,`leaf dispatch control not isolated: ${leaf} => ${JSON.stringify(failures)}`);
  });
}
// Q182 U6 writer-dispatcher allowlist: only gentle-orchestrator may grant a
// writer; an explicit allow, a permissive wildcard or a matching glob elsewhere leaks.
control(3,()=>{assert(writerDispatcherFailures(agents).length===0,`real writer-dispatcher config rejected: ${JSON.stringify(writerDispatcherFailures(agents))}`);});
for(const writer of ["gentle-ai-worker","frontend-apply","frontend-apply-local"]){
  control(3,()=>{
    const mutated=cloneAgents();
    mutated["synthetic-dispatcher"]={permission:{task:{"*":"deny",[writer]:"allow"}}};
    const failures=writerDispatcherFailures(mutated);
    const expected=`WRITER_DISPATCH_GRANTED_OUTSIDE_ALLOWLIST: synthetic-dispatcher.${writer}`;
    assert(failures.length===1&&failures[0]===expected,`explicit allow control not isolated: ${writer} => ${JSON.stringify(failures)}`);
  });
}
for(const writer of ["gentle-ai-worker","frontend-apply","frontend-apply-local"]){
  control(3,()=>{
    const mutated=cloneAgents();
    const task={"*":"ask"};
    for(const other of ["gentle-ai-worker","frontend-apply","frontend-apply-local"]){
      if(other!==writer) task[other]="deny";
    }
    mutated["synthetic-wildcard"]={permission:{task}};
    const failures=writerDispatcherFailures(mutated);
    const expected=`WRITER_DISPATCH_WILDCARD_GRANT_OUTSIDE_ALLOWLIST: synthetic-wildcard.${writer}`;
    assert(failures.length===1&&failures[0]===expected,`wildcard leak control not isolated: ${writer} => ${JSON.stringify(failures)}`);
  });
}
for(const writer of ["gentle-ai-worker","frontend-apply","frontend-apply-local"]){
  control(3,()=>{
    const mutated=cloneAgents();
    mutated["gentle-orchestrator"].permission.task[writer]="deny";
    const failures=writerDispatcherFailures(mutated);
    const expected=`WRITER_DISPATCHER_GRANT_MISSING: gentle-orchestrator.${writer}`;
    assert(failures.length===1&&failures[0]===expected,`orchestrator grant removal control not isolated: ${writer} => ${JSON.stringify(failures)}`);
  });
}
control(3,()=>{
  const mutated=cloneAgents();
  mutated["frontend-dev"].permission.task["gentle-ai-worker"]="allow";
  const failures=writerDispatcherFailures(mutated);
  const expected="WRITER_DISPATCH_GRANTED_OUTSIDE_ALLOWLIST: frontend-dev.gentle-ai-worker";
  assert(failures.length===1&&failures[0]===expected,`frontend lane scope control not isolated: ${JSON.stringify(failures)}`);
});
control(3,()=>{
  const mutated=cloneAgents();
  mutated["frontend-dev"].permission.task["frontend-apply"]="allow";
  const failures=writerDispatcherFailures(mutated);
  const expected="WRITER_DISPATCH_GRANTED_OUTSIDE_ALLOWLIST: frontend-dev.frontend-apply";
  assert(failures.length===1&&failures[0]===expected,`frontend lane frontend-apply scope control not isolated: ${JSON.stringify(failures)}`);
});
// V2 rule order: the last matching rule wins, so a "*" ask moved after the
// writer denies re-opens all three writers on frontend-dev-premium.
control(3,()=>{
  const mutated=cloneAgents();
  const task=mutated["frontend-dev-premium"].permission.task;
  const wildcard=task["*"];
  assert(wildcard==="ask",`frontend-dev-premium wildcard changed: ${JSON.stringify(wildcard)}`);
  delete task["*"];
  task["*"]=wildcard;
  const failures=writerDispatcherFailures(mutated);
  const expected=[
    "WRITER_DISPATCH_WILDCARD_GRANT_OUTSIDE_ALLOWLIST: frontend-dev-premium.gentle-ai-worker",
    "WRITER_DISPATCH_WILDCARD_GRANT_OUTSIDE_ALLOWLIST: frontend-dev-premium.frontend-apply",
    "WRITER_DISPATCH_WILDCARD_GRANT_OUTSIDE_ALLOWLIST: frontend-dev-premium.frontend-apply-local",
  ];
  assert(JSON.stringify(failures)===JSON.stringify(expected),`late wildcard control not isolated: ${JSON.stringify(failures)}`);
});
// SEC-1: malformed entries and task maps fail closed instead of being
// skipped; an absent map is a gap too, unless the task tool is disabled.
for(const [label,entry] of [
  ["scalar","allow"],
  ["null",null],
  ["array",[]],
]){
  control(3,()=>{
    const mutated=cloneAgents();
    mutated["synthetic-malformed-agent"]=entry;
    const failures=writerDispatcherFailures(mutated);
    const expected="WRITER_DISPATCH_AGENT_MALFORMED: synthetic-malformed-agent";
    assert(failures.length===1&&failures[0]===expected,`malformed agent ${label} control not isolated: ${JSON.stringify(failures)}`);
  });
}
for(const [label,task] of [
  ["null",null],
  ["array",[]],
  ["number",7],
  ["boolean",true],
]){
  control(3,()=>{
    const mutated=cloneAgents();
    mutated["synthetic-malformed-task"]={permission:{task}};
    const failures=writerDispatcherFailures(mutated);
    const expected="WRITER_DISPATCH_TASK_MAP_MALFORMED: synthetic-malformed-task";
    assert(failures.length===1&&failures[0]===expected,`malformed task ${label} control not isolated: ${JSON.stringify(failures)}`);
  });
}
control(3,()=>{
  const mutated=cloneAgents();
  mutated["synthetic-absent-task"]={permission:{}};
  const failures=writerDispatcherFailures(mutated);
  const expected="WRITER_DISPATCH_TASK_MAP_ABSENT: synthetic-absent-task";
  assert(failures.length===1&&failures[0]===expected,`absent task map control not isolated: ${JSON.stringify(failures)}`);
  const disabled=cloneAgents();
  disabled["synthetic-task-disabled"]={permission:{},tools:{task:false}};
  assert(writerDispatcherFailures(disabled).length===0,"task:false control rejected");
  const empty=cloneAgents();
  empty["synthetic-empty-task"]={permission:{task:{}}};
  const emptyFailures=writerDispatcherFailures(empty);
  assert(emptyFailures.length===3&&emptyFailures.every((failure)=>failure.startsWith("WRITER_DISPATCH_NO_DENY_OUTSIDE_ALLOWLIST: synthetic-empty-task.")),`empty map control not isolated: ${JSON.stringify(emptyFailures)}`);
  const noMatch=cloneAgents();
  noMatch["synthetic-no-match"]={permission:{task:{"vision":"allow"}}};
  const matchFailures=writerDispatcherFailures(noMatch);
  assert(matchFailures.length===3&&matchFailures.every((failure)=>failure.startsWith("WRITER_DISPATCH_NO_DENY_OUTSIDE_ALLOWLIST: synthetic-no-match.")),`no-matching-rule control not isolated: ${JSON.stringify(matchFailures)}`);
});
for(const writer of ["gentle-ai-worker","frontend-apply","frontend-apply-local"]){
  control(3,()=>{
    const mutated=cloneAgents();
    mutated["synthetic-string-allow"]={permission:{task:"allow"}};
    const failures=writerDispatcherFailures(mutated);
    const expected=`WRITER_DISPATCH_WILDCARD_GRANT_OUTSIDE_ALLOWLIST: synthetic-string-allow.${writer}`;
    assert(failures.includes(expected),`string allow control missed ${expected}: ${JSON.stringify(failures)}`);
  });
}
control(3,()=>{
  const mutated=cloneAgents();
  mutated["synthetic-string-deny"]={permission:{task:"deny"}};
  const failures=writerDispatcherFailures(mutated);
  assert(failures.length===0,`string deny control rejected: ${JSON.stringify(failures)}`);
});
control(3,()=>{
  const mutated=cloneAgents();
  mutated["synthetic-string-bogus"]={permission:{task:"grant-everything"}};
  const failures=writerDispatcherFailures(mutated);
  const expected="WRITER_DISPATCH_TASK_MAP_MALFORMED: synthetic-string-bogus";
  assert(failures.length===1&&failures[0]===expected,`string bogus control not isolated: ${JSON.stringify(failures)}`);
});
// SEC-2: partial glob grants leak; exact and glob denies pass; the local worker
// is not a guarded writer. A1: "gentle-*" next to an exact deny still leaks.
control(3,()=>{
  const mutated=cloneAgents();
  mutated["synthetic-glob-leak"]={permission:{task:{"*":"deny","frontend-apply-l*":"allow"}}};
  const failures=writerDispatcherFailures(mutated);
  const expected="WRITER_DISPATCH_GLOB_GRANT_OUTSIDE_ALLOWLIST: synthetic-glob-leak.frontend-apply-local";
  assert(failures.length===1&&failures[0]===expected,`glob leak control not isolated: ${JSON.stringify(failures)}`);
});
control(3,()=>{
  const mutated=cloneAgents();
  mutated["synthetic-glob-ask"]={permission:{task:{"gentle-ai-*":"ask","frontend-apply":"deny","frontend-apply-local":"deny"}}};
  const failures=writerDispatcherFailures(mutated);
  const expected="WRITER_DISPATCH_GLOB_GRANT_OUTSIDE_ALLOWLIST: synthetic-glob-ask.gentle-ai-worker";
  assert(failures.length===1&&failures[0]===expected,`glob ask control not isolated: ${JSON.stringify(failures)}`);
});
control(3,()=>{
  const mutated=cloneAgents();
  mutated["synthetic-gentle-glob"]={permission:{task:{"*":"deny","gentle-ai-worker":"deny","gentle-*":"allow"}}};
  const failures=writerDispatcherFailures(mutated);
  const expected="WRITER_DISPATCH_GLOB_GRANT_OUTSIDE_ALLOWLIST: synthetic-gentle-glob.gentle-ai-worker";
  assert(failures.length===1&&failures[0]===expected,`gentle glob leak control not isolated: ${JSON.stringify(failures)}`);
});
control(3,()=>{
  const mutated=cloneAgents();
  mutated["synthetic-glob-deny"]={permission:{task:{"*":"deny","frontend-*":"deny"}}};
  const failures=writerDispatcherFailures(mutated);
  assert(failures.length===0,`glob deny control rejected: ${JSON.stringify(failures)}`);
});
control(3,()=>{
  const mutated=cloneAgents();
  mutated["synthetic-exact-deny"]={permission:{task:{"*":"deny","frontend-apply":"deny"}}};
  const failures=writerDispatcherFailures(mutated);
  assert(failures.length===0,`exact deny control rejected: ${JSON.stringify(failures)}`);
});
control(3,()=>{
  const mutated=cloneAgents();
  mutated["synthetic-local"]={permission:{task:{"*":"deny","gentle-ai-worker-local":"allow"}}};
  const failures=writerDispatcherFailures(mutated);
  assert(failures.length===0&&!failures.some((failure)=>failure.includes("synthetic-local")),`local worker non-match control rejected: ${JSON.stringify(failures)}`);
});
console.log(`coverage-group-3-taskgraph: ${coverageCounts[3]} controls passed`);

// Group 4: execute the production family-rejection loop against configured and
// runtime fixtures for the Q182 pairs (A7): worker/lean verifier, orchestrator/worker.
// A configured pair agent that is missing fails instead of passing silently.
control(4,()=>{
  for(const [writer,reviewer] of familyPairs) assert(agents[writer]?.model&&agents[reviewer]?.model,`family pair model missing: ${writer}/${reviewer}`);
  const failures=runPrimaryReviewFamilyLoop(agents,(name)=>({model:agents[name]?.model}));
  assert(failures.length===0,`real configured/runtime family pairs rejected: ${JSON.stringify(failures)}`);
});
control(4,()=>{
  const failures=runPrimaryReviewFamilyLoop(agents,(name)=>independentRuntime[name]);
  assert(failures.length===0,`independent runtime family fixture rejected: ${JSON.stringify(failures)}`);
});
for(const [writer,reviewer] of familyPairs){
  control(4,()=>{
    const configured=cloneAgents();
    delete configured[reviewer];
    const failures=runPrimaryReviewFamilyLoop(configured,(name)=>({model:agents[name]?.model}));
    const expected=`PRIMARY_REVIEW_PAIR_AGENT_MISSING: ${writer} and ${reviewer}`;
    assert(failures.includes(expected),`missing-agent control missed ${expected}: ${JSON.stringify(failures)}`);
  });
  for(const branch of ["configured","runtime"]){
    for(const side of ["writer","reviewer"]){
      for(const mutation of ["same","unknown"]){
        control(4,()=>{
          const configured=cloneAgents();
          const runtime={};
          for(const name of Object.keys(agents)) runtime[name]={model:agents[name].model};
          const other=side==="writer"?reviewer:writer;
          const target=side==="writer"?writer:reviewer;
          const otherFamily=modelFamily(agents[other].model);
          assert(otherFamily,`family fixture missing for ${other}`);
          const badModel=mutation==="same"?familyModel(otherFamily):"synthetic/no-family";
          if(branch==="configured") configured[target].model=badModel;
          else runtime[target].model=badModel;
          const failures=runPrimaryReviewFamilyLoop(configured,(name)=>runtime[name]);
          if(mutation==="same"){
            const expected=`PRIMARY_REVIEW_SAME_FAMILY: ${branch} ${writer} and ${reviewer} both use ${otherFamily}`;
            assert(failures.includes(expected),`same-family ${branch}/${side} control missed ${expected}: ${JSON.stringify(failures)}`);
            assert(failures.filter((failure)=>failure===expected).length===1,`same-family ${branch}/${side} control duplicated: ${JSON.stringify(failures)}`);
          }else{
            const writerModel=branch==="configured"?configured[writer].model:runtime[writer].model;
            const reviewerModel=branch==="configured"?configured[reviewer].model:runtime[reviewer].model;
            const expected=`PRIMARY_REVIEW_FAMILY_UNKNOWN: ${branch} ${writer}=${show(normalizeModel(writerModel))}, ${reviewer}=${show(normalizeModel(reviewerModel))}`;
            assert(failures.includes(expected),`unknown-family ${branch}/${side} control missed ${expected}: ${JSON.stringify(failures)}`);
            assert(failures.filter((failure)=>failure===expected).length===1,`unknown-family ${branch}/${side} control duplicated: ${JSON.stringify(failures)}`);
          }
        });
      }
    }
  }
}
console.log(`coverage-group-4-family: ${coverageCounts[4]} controls passed`);

const coverageTotal=Object.values(coverageCounts).reduce((sum,value)=>sum+value,0);
console.log(`coverage-total: ${coverageTotal} controls passed`);
"""


PROMPT_BUDGET_CONTROLS = r"""
assert(promptBudgetFailures(agents).length===0,"real prompt budget rejected");
const promptOver={"pm-synthetic":{prompt:"x".repeat(6000)},"gentle-orchestrator":{prompt:"y".repeat(200000)}};
const promptOverFailures=promptBudgetFailures(promptOver);
assert(promptOverFailures.length===1 && promptOverFailures[0].includes("pm-synthetic=6000"),"PM prompt cap control is vacuous");
assert(promptBudgetFailures({"pm-synthetic":{prompt:"x".repeat(5999)}}).length===0,"under-cap PM rejected");
assert(promptBudgetFailures({"gentle-orchestrator":{prompt:"y".repeat(200000)}}).length===0,"orchestrator prompt was capped");
const astralUnder=promptBudgetFailures({"pm-synthetic":{prompt:"\u{1F600}".repeat(5999)}});
assert(astralUnder.length===0,"codepoint under-cap PM rejected by a UTF-16 count");
const astralOver=promptBudgetFailures({"pm-synthetic":{prompt:"\u{1F600}".repeat(6000)}});
assert(astralOver.length===1 && astralOver[0].includes("pm-synthetic=6000"),"codepoint cap control is vacuous");
"""


def permission_failures(agents):
    failures = []
    for name in ALLOWED_AGENTS:
        permission = agents.get(name, {}).get("permission", {})
        if permission.get(PIPELINE_RUN) != "allow":
            failures.append(f"{name}.{PIPELINE_RUN}")
        if permission.get(PERSIST) != "ask":
            failures.append(f"{name}.{PERSIST}")
        if permission.get(ASSESS) != "allow":
            failures.append(f"{name}.{ASSESS}")
        if permission.get(DIFF_READ) != "allow":
            failures.append(f"{name}.{DIFF_READ}")
    for name, agent in agents.items():
        if name in ALLOWED_AGENTS:
            continue
        permission = agent.get("permission", {})
        for tool in (PIPELINE_RUN, PERSIST, ASSESS, DIFF_READ):
            if tool in permission:
                failures.append(f"{name}.{tool}")
    return failures


class ReviewPipelinePermissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = load_resolved_config(CONFIG_PATH)
        cls.agents = cls.config["agent"]
        cls.verifier = verifier_text()

    def test_orchestrator_receives_exact_permissions(self):
        self.assertEqual(self.config["permission"][PIPELINE_RUN], "deny")
        self.assertEqual(self.config["permission"][PERSIST], "deny")
        self.assertEqual(self.config["permission"][ASSESS], "deny")
        self.assertEqual(self.config["permission"][DIFF_READ], "deny")
        for name in ALLOWED_AGENTS:
            self.assertEqual(self.agents[name]["permission"][PIPELINE_RUN], "allow")
            self.assertEqual(self.agents[name]["permission"][PERSIST], "ask")
            self.assertEqual(self.agents[name]["permission"][ASSESS], "allow")
            self.assertEqual(self.agents[name]["permission"][DIFF_READ], "allow")
        self.assertEqual(permission_failures(self.agents), [])

    def test_missing_pipeline_grant_is_detected(self):
        agents = json.loads(json.dumps(self.agents))
        del agents["gentle-orchestrator"]["permission"][PIPELINE_RUN]
        self.assertIn(f"gentle-orchestrator.{PIPELINE_RUN}", permission_failures(agents))

    def test_wrong_persist_permission_is_detected(self):
        agents = json.loads(json.dumps(self.agents))
        agents["gentle-orchestrator"]["permission"][PERSIST] = "allow"
        self.assertIn(f"gentle-orchestrator.{PERSIST}", permission_failures(agents))

    def test_missing_assess_grant_is_detected(self):
        agents = json.loads(json.dumps(self.agents))
        self.assertEqual(agents["gentle-orchestrator"]["permission"][ASSESS], "allow")
        del agents["gentle-orchestrator"]["permission"][ASSESS]
        self.assertIn(f"gentle-orchestrator.{ASSESS}", permission_failures(agents))

    def test_missing_diff_read_grant_is_detected(self):
        agents = json.loads(json.dumps(self.agents))
        del agents["gentle-orchestrator"]["permission"][DIFF_READ]
        self.assertIn(f"gentle-orchestrator.{DIFF_READ}", permission_failures(agents))

    def test_grant_to_another_agent_is_detected(self):
        agents = json.loads(json.dumps(self.agents))
        agents["general"]["permission"][PERSIST] = "ask"
        agents["general"]["permission"][ASSESS] = "allow"
        self.assertIn(f"general.{PERSIST}", permission_failures(agents))
        self.assertIn(f"general.{ASSESS}", permission_failures(agents))
        agents["general"]["permission"][DIFF_READ] = "allow"
        self.assertIn(f"general.{DIFF_READ}", permission_failures(agents))

    def test_verifier_gates_both_tools_and_exempts_only_allow_exceptions(self):
        gated = self.verifier.split("const gatedHostMutations=[", 1)[1].split("]", 1)[0]
        self.assertIn(f'"{PIPELINE_RUN}"', gated)
        self.assertIn(f'"{PERSIST}"', gated)
        self.assertNotIn('name!=="host_review_start"', self.verifier)
        self.assertNotIn("ORCHESTRATOR_HOST_REVIEW_START_NOT_ALLOW", self.verifier)
        self.assertIn('name!=="host_review_materialize"', self.verifier)
        self.assertIn(f'name!=="{PIPELINE_RUN}"', self.verifier)
        self.assertIn("hostReviewPipelineRunExceptionFailures", self.verifier)
        self.assertIn("hostReviewPersistFailures", self.verifier)
        self.assertIn("hostReviewAssessFailures", self.verifier)
        self.assertIn("HOST_REVIEW_ASSESS_OMITTED_POSITIVE_CONTROL_FAILED", self.verifier)
        self.assertIn("hostReviewNewGrantSweepFailures", self.verifier)

    def test_coordinator_inventory_uses_shared_set_without_hardcoded_triple(self):
        self.assertEqual(hardcoded_coordinator_triple_lines(self.verifier), [])
        self.assertIn('const coordinatorAgents=["gentle-orchestrator"]', self.verifier)
        self.assertNotIn("gentle-orchestrator-legacy", self.verifier)
        planted = "\n".join(
            ["// mutation control", 'for (const name of ["gentle-orchestrator","pm-odd","pm-systematic"]) {']
        )
        self.assertEqual(hardcoded_coordinator_triple_lines(planted), [2])

    def test_extracted_verifier_functions_pass_and_detect_reverted_controls(self):
        names = (
            "hostReviewAssessFailures",
            "hostReviewDiffReadFailures",
            "hostReviewPipelineRunFailures",
            "hostReviewPersistFailures",
            "hostReviewNewGlobalDefaultFailures",
            "hostReviewNewToolFailures",
            "hostReviewPipelineRunExceptionFailures",
            "hostReviewNewGrantSweepFailures",
            "orchestratorBriefContractFailures",
            "coordinatorTaskGraphFailures",
            "writerDispatcherFailures",
            "lastTaskRule",
            "wildcardMatch",
            "normalizeModel",
            "modelFamily",
            "promptBudgetFailures",
        )
        extracted = []
        for name in names:
            start = self.verifier.index(f"function {name}(")
            brace = self.verifier.index("{", start)
            depth = 0
            for index in range(brace, len(self.verifier)):
                if self.verifier[index] == "{":
                    depth += 1
                elif self.verifier[index] == "}":
                    depth -= 1
                    if depth == 0:
                        extracted.append(self.verifier[start : index + 1])
                        break
            else:
                self.fail(f"unterminated verifier function: {name}")
        declarations = "\n".join(
            extract_declaration(self.verifier, name)
            for name in ("pmAgents", "coordinatorAgents", "WRITER_DISPATCHERS", "FRONTEND_LANE", "WRITER_DISPATCH_ALLOWLIST", "WRITER_REQUIRED_GRANTS")
        )
        self.assertIn(
            'const coordinatorAgents=["gentle-orchestrator"]',
            declarations,
            "coordinator set must match the narrowed orchestrator-only list",
        )
        family_marker = 'for (const [writer,reviewer] of [["gentle-ai-worker","gentle-ai-verify-lean"]'
        family_loop = extract_braced_block(self.verifier, family_marker)
        for writer, reviewer in (
            ("gentle-ai-worker", "gentle-ai-verify-lean"),
            ("gentle-orchestrator", "gentle-ai-worker"),
        ):
            self.assertEqual(
                family_loop.count(f'["{writer}","{reviewer}"]'),
                1,
                f"family loop must contain exactly one {writer}/{reviewer} pair",
            )
        self.assertNotIn(
            'for (const [writer,reviewer] of [["general","gentle-orchestrator"],'
            '["gentle-ai-worker","gentle-ai-verify"]])',
            self.verifier,
            "legacy two-pair family loop must be replaced",
        )
        prompt_sizes = {
            name: len(agent["prompt"])
            for name, agent in self.agents.items()
            if isinstance(agent.get("prompt"), str)
        }
        coverage_controls = (
            COVERAGE_CONTROLS_TEMPLATE
            .replace("__LEAF_AGENTS__", json.dumps(LEAF_DISPATCH_AGENTS))
            .replace("__FAMILY_LOOP__", family_loop)
        )
        for placeholder in (
            "__LEAF_AGENTS__",
            "__FAMILY_LOOP__",
        ):
            self.assertNotIn(placeholder, coverage_controls)
        gated_source = self.verifier.split("const gatedHostMutations=[", 1)[1].split("]", 1)[0]
        gated = re.findall(r'"([^"]+)"', gated_source)
        # Q156: the five capture keys leave the gated array for the explicit
        # allowed list; assert the absence and extract the parallel declaration.
        capture_allowed_name, capture_allowed = extract_capture_allowlist(self.verifier)
        self.assertEqual(set(capture_allowed), set(REVIEW_CAPTURE_KEYS))
        self.assertTrue(capture_allowed_name, "capture allowed list declaration must be named")
        for key in REVIEW_CAPTURE_KEYS:
            self.assertNotIn(
                key,
                gated,
                f"{key} must leave gatedHostMutations for the explicit allowed list",
            )
        script = "\n".join(extracted) + "\n" + declarations + "\n" + f"""
const agents={json.dumps(self.agents)};
const cloneAgents=()=>JSON.parse(JSON.stringify(agents));
const gated={json.dumps(gated)};
const cfgPerm=(agent,tool)=>agent?.permission?.[tool];
const show=(value)=>JSON.stringify(value);
const assert=(condition,message)=>{{if(!condition)throw new Error(message)}};
for(const name of {json.dumps(sorted(ALLOWED_AGENTS))}){{
  assert(hostReviewAssessFailures(name,agents[name]).length===0,`assess grant rejected: ${{name}}`);
  assert(hostReviewDiffReadFailures(name,agents[name]).length===0,`diff-read grant rejected: ${{name}}`);
  assert(hostReviewPipelineRunFailures(name,agents[name]).length===0,`pipeline grant rejected: ${{name}}`);
  assert(hostReviewPersistFailures(name,agents[name]).length===0,`persist grant rejected: ${{name}}`);
}}
assert(hostReviewPipelineRunExceptionFailures(gated,agents["gentle-orchestrator"]).length===0,"orchestrator exception rejected");
assert(hostReviewNewGrantSweepFailures(agents).length===0,"negative sweep rejected configured agents");
assert(hostReviewNewGlobalDefaultFailures("host_review_pipeline_run","deny").length===0,"pipeline default rejected");
assert(hostReviewNewGlobalDefaultFailures("host_review_persist","deny").length===0,"persist default rejected");
assert(hostReviewNewGlobalDefaultFailures("host_review_assess","deny").length===0,"assess default rejected");
assert(hostReviewNewGlobalDefaultFailures("host_review_diff_read","deny").length===0,"diff-read default rejected");
assert(hostReviewNewGlobalDefaultFailures("host_review_pipeline_run","allow").length===1,"pipeline default control is vacuous");
assert(hostReviewNewGlobalDefaultFailures("host_review_persist","ask").length===1,"persist default control is vacuous");
assert(hostReviewNewGlobalDefaultFailures("host_review_assess","allow").length===1,"assess default control is vacuous");
assert(hostReviewNewGlobalDefaultFailures("host_review_diff_read","allow").length===1,"diff-read default control is vacuous");
assert(hostReviewPipelineRunFailures("omitted",{{permission:{{}}}}).length===1,"pipeline omission control is vacuous");
assert(hostReviewPipelineRunFailures("wrong",{{permission:{{host_review_pipeline_run:"ask"}}}}).length===1,"pipeline value control is vacuous");
assert(hostReviewAssessFailures("omitted",{{permission:{{}}}}).length===1,"assess omission control is vacuous");
assert(hostReviewAssessFailures("wrong",{{permission:{{host_review_assess:"ask"}}}}).length===1,"assess value control is vacuous");
assert(hostReviewDiffReadFailures("omitted",{{permission:{{}}}}).length===1,"diff-read omission control is vacuous");
assert(hostReviewDiffReadFailures("wrong",{{permission:{{host_review_diff_read:"ask"}}}}).length===1,"diff-read value control is vacuous");
assert(hostReviewPersistFailures("omitted",{{permission:{{}}}}).length===1,"persist omission control is vacuous");
assert(hostReviewPersistFailures("wrong",{{permission:{{host_review_persist:"allow"}}}}).length===1,"persist value control is vacuous");
assert(hostReviewNewToolFailures("omitted",{{tools:{{}}}}).length===4,"tool omission control is vacuous");
for(const tool of ["host_review_assess","host_review_diff_read","host_review_pipeline_run","host_review_persist"]) assert(hostReviewNewToolFailures("disabled",{{tools:{{[tool]:false}}}}).some(failure=>failure.endsWith(tool)),`tool value control is vacuous: ${{tool}}`);
assert(hostReviewPipelineRunExceptionFailures(gated.filter(name=>name!=="host_review_pipeline_run"),{{permission:{{host_review_pipeline_run:"allow"}}}}).length===1,"exception omission control is vacuous");
assert(hostReviewPipelineRunExceptionFailures(gated,{{permission:{{host_review_pipeline_run:"ask"}}}}).length===1,"exception value control is vacuous");
for(const tool of ["host_review_assess","host_review_diff_read","host_review_pipeline_run","host_review_persist"]) assert(hostReviewNewGrantSweepFailures({{"synthetic-fourth-agent":{{permission:{{[tool]:"allow"}}}}}}).length===1,`sweep control is vacuous: ${{tool}}`);
console.log("extracted verifier assertions and positive controls passed");
""" + "\n" + PROMPT_BUDGET_CONTROLS + "\n" + coverage_controls
        try:
            runtime = shutil.which("bun") or "bun"
            with tempfile.TemporaryDirectory() as tmp:
                script_path = Path(tmp) / "verifier-harness.ts"
                script_path.write_text(script, encoding="utf-8")
                result = subprocess.run(
                    [runtime, str(script_path)],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    check=False,
                )
        except PermissionError:
            self.skipTest("sandbox policy denies child Bun processes; run the extracted verifier harness directly")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        print(result.stdout)
        self.assertIn("extracted verifier assertions and positive controls passed", result.stdout)
        for name, size in prompt_sizes.items():
            self.assertIn(f"prompt-size: {name}={size}", result.stdout)
        for marker in (
            "coverage-group-2-handoff: 4 controls passed",
            "coverage-group-3-taskgraph: 41 controls passed",
            "coverage-group-4-family: 20 controls passed",
            "coverage-total: 65 controls passed",
        ):
            self.assertIn(marker, result.stdout)


class HostFixedToolPermissionTests(unittest.TestCase):
    """Q90 T3a1: the orchestrator-only plan-write and test-run fixed tools."""

    @classmethod
    def setUpClass(cls):
        cls.config = load_resolved_config(CONFIG_PATH)
        cls.agents = cls.config["agent"]
        cls.verifier = verifier_text()
        cls.prompt = cls.agents["gentle-orchestrator"]["prompt"]

    def run_controls(self, body, fragments=None):
        bun = shutil.which("bun")
        if bun is None:
            self.skipTest("Bun runtime not found on PATH; extracted verifier harness requires Bun")
        functions = "\n".join(
            extract_braced_block(self.verifier, f"function {name}(")
            for name in HOST_TOOL_FUNCTION_NAMES
        )
        script = (
            'import { readFileSync } from "node:fs";\n'
            "const show=(value)=>JSON.stringify(value);\n"
            "const cfgPerm=(agent,tool)=>agent?.permission?.[tool];\n"
            "const assert=(condition,message)=>{if(!condition)throw new Error(message)};\n"
            + functions
            + "\nconst config=JSON.parse(readFileSync(process.env.HOST_TOOL_CONFIG_PATH,\"utf8\"));\n"
            "const agents=config.agent;\nconst gp=config.permission;\n"
            "const prompt=readFileSync(process.env.HOST_TOOL_PROMPT_PATH,\"utf8\");\n"
            "const fragments=JSON.parse(readFileSync(process.env.HOST_TOOL_FRAGMENTS_PATH,\"utf8\"));\n"
            + body
        )
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            paths = {
                "HOST_TOOL_CONFIG_PATH": tmp_path / "config.json",
                "HOST_TOOL_PROMPT_PATH": tmp_path / "prompt.txt",
                "HOST_TOOL_FRAGMENTS_PATH": tmp_path / "fragments.json",
            }
            paths["HOST_TOOL_CONFIG_PATH"].write_text(json.dumps(self.config), encoding="utf-8")
            paths["HOST_TOOL_PROMPT_PATH"].write_text(self.prompt, encoding="utf-8")
            paths["HOST_TOOL_FRAGMENTS_PATH"].write_text(
                json.dumps(list(fragments or HOST_TOOL_PROMPT_FRAGMENTS)), encoding="utf-8"
            )
            script_path = tmp_path / "controls.ts"
            script_path.write_text(script, encoding="utf-8")
            environment = dict(os.environ)
            environment.update({key: str(value) for key, value in paths.items()})
            try:
                result = subprocess.run(
                    [bun, str(script_path)],
                    cwd=ROOT, capture_output=True, text=True, env=environment, check=False,
                )
            except PermissionError:
                self.skipTest("sandbox policy denies child Bun processes")
            except (FileNotFoundError, OSError):
                self.skipTest("Bun runtime could not be executed; run the extracted verifier harness directly")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_actual_config_and_tool_maps(self):
        self.assertEqual(self.config["permission"][HOST_TEST_RUN], "deny")
        self.assertEqual(self.config["permission"][HOST_PLAN_WRITE], "deny")
        permission = self.agents["gentle-orchestrator"]["permission"]
        self.assertEqual(permission[HOST_TEST_RUN], "allow")
        self.assertEqual(permission[HOST_PLAN_WRITE], "ask")
        for name, agent in self.agents.items():
            if name != "gentle-orchestrator" and HOST_TEST_RUN in agent.get("permission", {}):
                with self.subTest(agent=name):
                    self.assertEqual(agent["permission"][HOST_TEST_RUN], "deny")
        maps = [("global", self.config.get("tools", {}))] + [
            (name, agent.get("tools", {})) for name, agent in self.agents.items()
        ]
        for name, tools in maps:
            self.assertNotIn(HOST_TEST_RUN, tools)
            self.assertNotIn(HOST_PLAN_WRITE, tools)
        self.run_controls(
            'assert(hostTestRunGlobalDefaultFailures(gp.host_test_run).length===0,"test-run default");\n'
            'assert(hostPlanWriteGlobalDefaultFailures(gp.host_plan_write).length===0,"plan-write default");\n'
            'assert(hostTestRunOrchestratorFailures(agents["gentle-orchestrator"]).length===0,"test-run grant");\n'
            'assert(hostPlanWriteOrchestratorFailures(agents["gentle-orchestrator"]).length===0,"plan-write grant");\n'
            'assert(hostTestRunGrantSweepFailures(agents).length===0,"test-run sweep");\n'
            'assert(hostPlanWriteGrantSweepFailures(agents,["gentle-orchestrator"]).length===0,"plan-write sweep");\n'
        )

    def test_negative_controls_remove_or_flip_grants(self):
        self.run_controls(
            r'''
const removed=JSON.parse(JSON.stringify(agents));
delete removed["gentle-orchestrator"].permission.host_test_run;
delete removed["gentle-orchestrator"].permission.host_plan_write;
assert(hostTestRunOrchestratorFailures(removed["gentle-orchestrator"]).includes('ORCHESTRATOR_HOST_TEST_RUN_NOT_ALLOW: undefined'),"missing test-run");
assert(hostPlanWriteOrchestratorFailures(removed["gentle-orchestrator"]).includes('ORCHESTRATOR_HOST_PLAN_WRITE_NOT_ASK: undefined'),"missing plan-write");
const wrong=JSON.parse(JSON.stringify(agents));
wrong["gentle-orchestrator"].permission.host_test_run="ask";
wrong["gentle-orchestrator"].permission.host_plan_write="allow";
assert(hostTestRunOrchestratorFailures(wrong["gentle-orchestrator"]).includes('ORCHESTRATOR_HOST_TEST_RUN_NOT_ALLOW: "ask"'),"test-run ask");
assert(hostPlanWriteOrchestratorFailures(wrong["gentle-orchestrator"]).includes('ORCHESTRATOR_HOST_PLAN_WRITE_NOT_ASK: "allow"'),"plan-write allow");
assert(hostTestRunGlobalDefaultFailures("allow").includes('HOST_TEST_RUN_GLOBAL_DEFAULT_NOT_DENY: "allow"'),"global test-run");
assert(hostTestRunGlobalDefaultFailures("ask").includes('HOST_TEST_RUN_GLOBAL_DEFAULT_NOT_DENY: "ask"'),"global test-run ask");
assert(hostPlanWriteGlobalDefaultFailures("allow").includes('HOST_PLAN_WRITE_GLOBAL_DEFAULT_NOT_DENY: "allow"'),"global plan-write");
assert(hostPlanWriteGlobalDefaultFailures("ask").includes('HOST_PLAN_WRITE_GLOBAL_DEFAULT_NOT_DENY: "ask"'),"global plan-write ask");
for (const name of ["general","odd-apply","gentle-ai-worker","review-risk","vision","synthetic-agent"]) {
  for (const value of ["ask","allow"]) {
    const failures=hostTestRunGrantSweepFailures({[name]:{permission:{host_test_run:value}}});
    assert(failures.some((failure)=>failure.includes(`HOST_TEST_RUN_GRANTED_OUTSIDE_ORCHESTRATOR: ${name}="${value}"`)),`sweep ${name}=${value}`);
  }
}
assert(hostTestRunGrantSweepFailures({"gentle-orchestrator":{permission:{host_test_run:"allow"}}}).length===0,"orchestrator allow");
assert(hostTestRunGrantSweepFailures({"general":{permission:{host_test_run:"deny"}}}).length===0,"explicit deny");
const planAllowed=["gentle-orchestrator"];
for (const name of ["general","odd-apply","gentle-ai-worker","review-risk","vision","synthetic-agent"]) {
  for (const value of ["ask","allow"]) {
    const failures=hostPlanWriteGrantSweepFailures({[name]:{permission:{host_plan_write:value}}},planAllowed);
    assert(failures.some((failure)=>failure.includes(`HOST_PLAN_WRITE_GRANTED_OUTSIDE_COORDINATORS: ${name}="${value}"`)),`plan-write sweep ${name}=${value}`);
  }
}
assert(hostPlanWriteGrantSweepFailures({"gentle-orchestrator":{permission:{host_plan_write:"ask"}}},planAllowed).length===0,"coordinator grants accepted");
assert(hostPlanWriteGrantSweepFailures({"synthetic-agent":{permission:{host_plan_write:"deny"}}, "synthetic-omitted":{permission:{}}},planAllowed).length===0,"deny and undefined non-grants accepted");
''')

    def test_prompt_clauses_and_removal_controls(self):
        self.run_controls(
            r'''
assert(hostToolPromptFailures(prompt).length===0,"real prompt rejected");
assert(hostToolPromptFailures("").length===fragments.length,"empty prompt");
for (const fragment of fragments) {
  const mutated=prompt.replace(fragment,"removed");
  assert(mutated!==prompt,`fragment absent: ${fragment}`);
  assert(hostToolPromptFailures(mutated).some((failure)=>failure.includes(JSON.stringify(fragment))),`removal control: ${fragment}`);
}
''')


    def test_plan_write_sweep_production_wiring_and_controls(self):
        self.assertIn(
            "for (const failure of hostPlanWriteGrantSweepFailures(deployedAgents,planWriterAgents)) fail(failure)",
            self.verifier,
        )
        self.assertIn("HOST_PLAN_WRITE_GRANT_SWEEP_POSITIVE_CONTROL_FAILED", self.verifier)
        self.run_controls(
            r'''
const allowed=["gentle-orchestrator"];
assert(hostPlanWriteGrantSweepFailures(agents,allowed).length===0,"real config plan-write sweep");
for (const value of ["ask","allow"]) {
  const synthetic=`synthetic-${value}-agent`;
  const detected=hostPlanWriteGrantSweepFailures({[synthetic]:{permission:{host_plan_write:value}}},allowed);
  assert(detected.includes(`HOST_PLAN_WRITE_GRANTED_OUTSIDE_COORDINATORS: ${synthetic}="${value}"`),`synthetic non-coordinator ${value}`);
}
assert(hostPlanWriteGrantSweepFailures({"gentle-orchestrator":{permission:{host_plan_write:"ask"}}},allowed).length===0,"synthetic coordinators accepted");
''')

    def test_global_host_deny_defaults_and_positive_control(self):
        start = self.verifier.index("// planner-handoff:begin")
        end = self.verifier.index("// planner-handoff:end", start)
        self.assertIn("function plannerHandoffFailures(", self.verifier[start:end])
        for key in ("host_plan_write", "host_gate_verdict", "host_task_mark"):
            self.assertEqual(self.config["permission"].get(key), "deny", key)
        self.run_controls(
            r'''
assert(JSON.stringify(plannerHandoffFailures(agents,gp))==="[]","real config global host denies rejected");
for (const key of ["host_plan_write","host_gate_verdict","host_task_mark"]) {
  const mutated={...gp,[key]:"ask"};
  const failures=plannerHandoffFailures(agents,mutated);
  assert(JSON.stringify(failures)===JSON.stringify(["PLANNER_GLOBAL_HOST_DENY_CHANGED"]),`mutating ${key} not caught: ${JSON.stringify(failures)}`);
}
''')

    def test_missing_bun_skips_cleanly(self):
        with mock.patch("shutil.which", return_value=None):
            with self.assertRaises(unittest.SkipTest) as raised:
                self.run_controls("")
        self.assertIn("Bun", str(raised.exception))

    def test_unexecutable_bun_skips_cleanly(self):
        with mock.patch("subprocess.run", side_effect=FileNotFoundError("missing bun")):
            with self.assertRaises(unittest.SkipTest) as raised:
                self.run_controls("")
        self.assertIn("Bun", str(raised.exception))
        self.assertNotIsInstance(raised.exception, AssertionError)


RELAY_REVIEW_AGENTS = [
    "asi-review-risk",
    "asi-review-resilience",
    "asi-review-readability",
    "asi-review-reliability",
    "asi-review-refuter",
    "asi-review-validator",
]
PLAIN_PROVIDER_REVIEW_AGENTS = [
    "review-risk",
    "review-resilience",
    "review-readability",
    "review-reliability",
    "review-refuter",
    "review-validator",
]


class ReviewDispatchPermissionTests(unittest.TestCase):
    """Q90 T3a2: raw task-map review-dispatch enforcement."""

    @classmethod
    def setUpClass(cls):
        cls.config = load_resolved_config(CONFIG_PATH)
        cls.agents = cls.config["agent"]
        cls.verifier = verifier_text()

    def predicate_source(self):
        self.assertIn(
            "function reviewDispatchFailures(",
            self.verifier,
            "missing production reviewDispatchFailures predicate",
        )
        return extract_braced_block(self.verifier, "function reviewDispatchFailures(")

    def declarations(self):
        return "\n".join(
            extract_declaration(self.verifier, name)
            for name in ("relayReviewAgents", "plainProviderReviewAgents")
        )

    def call_site(self):
        lines = [
            line.strip()
            for line in self.verifier.splitlines()
            if line.strip().startswith("for (const failure of reviewDispatchFailures(")
        ]
        self.assertEqual(len(lines), 1, "production reviewDispatchFailures call site must be unique")
        return lines[0]

    def run_script(self, body, predicate=None):
        prelude = (
            'import { readFileSync } from "node:fs";\n'
            'const agents=JSON.parse(readFileSync(process.env.REVIEW_DISPATCH_AGENTS_PATH,"utf8"));\n'
            'const expectedRelay=JSON.parse(readFileSync(process.env.REVIEW_DISPATCH_RELAY_PATH,"utf8"));\n'
            'const expectedPlain=JSON.parse(readFileSync(process.env.REVIEW_DISPATCH_PLAIN_PATH,"utf8"));\n'
            "const assert=(condition,message)=>{if(!condition)throw new Error(message)};\n"
            "const clone=()=>JSON.parse(JSON.stringify(agents));\n"
        )
        lane_guard = (
            'assert(JSON.stringify(relayReviewAgents)===JSON.stringify(expectedRelay),"production relay lane list drift");\n'
            'assert(JSON.stringify(plainProviderReviewAgents)===JSON.stringify(expectedPlain),"production plain lane list drift");\n'
        )
        script = (
            prelude
            + (predicate or self.predicate_source())
            + "\n"
            + self.declarations()
            + "\n"
            + lane_guard
            + body
        )
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            agents_path = tmp_path / "agents.json"
            relay_path = tmp_path / "relay.json"
            plain_path = tmp_path / "plain.json"
            script_path = tmp_path / "review-dispatch-controls.ts"
            agents_path.write_text(json.dumps(self.agents), encoding="utf-8")
            relay_path.write_text(json.dumps(RELAY_REVIEW_AGENTS), encoding="utf-8")
            plain_path.write_text(json.dumps(PLAIN_PROVIDER_REVIEW_AGENTS), encoding="utf-8")
            script_path.write_text(script, encoding="utf-8")
            environment = dict(os.environ)
            environment.update(
                {
                    "REVIEW_DISPATCH_AGENTS_PATH": str(agents_path),
                    "REVIEW_DISPATCH_RELAY_PATH": str(relay_path),
                    "REVIEW_DISPATCH_PLAIN_PATH": str(plain_path),
                }
            )
            try:
                return subprocess.run(
                    [shutil.which("bun") or "bun", str(script_path)],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    env=environment,
                    check=False,
                )
            except PermissionError:
                self.skipTest("sandbox policy denies child Bun processes")

    def assert_script(self, body):
        result = self.run_script(body)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_production_predicate_and_call_site_exist(self):
        self.predicate_source()
        call = self.call_site()
        self.assertIn("deployedAgents", call)
        self.assertIn("relayReviewAgents", call)
        self.assertIn("plainProviderReviewAgents", call)

    def test_real_config_accepted_and_every_orchestrator_lane_required(self):
        self.assert_script(
            r'''
assert(reviewDispatchFailures(agents,relayReviewAgents,plainProviderReviewAgents).length===0,"real config rejected");
for (const name of relayReviewAgents) {
  const mutated=clone();
  delete mutated["gentle-orchestrator"].permission.task[name];
  const failures=reviewDispatchFailures(mutated,relayReviewAgents,plainProviderReviewAgents);
  const expected=`RELAY_TASK_NOT_ALLOWED: ${name}`;
  assert(failures.length===1&&failures[0]===expected,`relay omission not isolated: ${name} => ${JSON.stringify(failures)}`);
}
for (const name of plainProviderReviewAgents) {
  for (const value of ["allow","ask"]) {
    const mutated=clone();
    mutated["gentle-orchestrator"].permission.task[name]=value;
    const failures=reviewDispatchFailures(mutated,relayReviewAgents,plainProviderReviewAgents);
    const expected=`PLAIN_PROVIDER_REVIEW_TASK_NOT_DENIED: ${name}`;
    assert(failures.length===1&&failures[0]===expected,`plain ${value} not isolated: ${name} => ${JSON.stringify(failures)}`);
  }
}
console.log("orchestrator lanes: 6 relay + 12 plain controls passed");
'''
        )

    def test_partial_glob_review_grants_fail_closed(self):
        result = self.assert_script(
            r'''
const partialGlobs=["asi-*","rev*","*risk","*-risk","*review*"];
const patternAgents=["vision","frontend-apply","gentle-ai-worker"];
for (const agentName of patternAgents) {
  for (const pattern of partialGlobs) {
    for (const value of ["allow","ask"]) {
      const mutated=clone();
      if (!mutated[agentName].permission) mutated[agentName].permission={};
      if (!mutated[agentName].permission.task||typeof mutated[agentName].permission.task!=="object"||Array.isArray(mutated[agentName].permission.task)) mutated[agentName].permission.task={"*":"deny"};
      mutated[agentName].permission.task[pattern]=value;
      const failures=reviewDispatchFailures(mutated,relayReviewAgents,plainProviderReviewAgents);
      const expected=`REVIEW_TASK_GRANTED_OUTSIDE_ORCHESTRATOR: ${agentName}.${pattern}="${value}"`;
      assert(failures.length===1&&failures[0]===expected,`${agentName}.${pattern}=${value} not isolated => ${JSON.stringify(failures)}`);
    }
  }
}
for (const pattern of partialGlobs) {
  for (const value of ["deny",false]) {
    const mutated=clone();
    mutated["vision"].permission.task[pattern]=value;
    const failures=reviewDispatchFailures(mutated,relayReviewAgents,plainProviderReviewAgents);
    assert(failures.length===0,`protective ${pattern}=${JSON.stringify(value)} rejected => ${JSON.stringify(failures)}`);
  }
}
const unrelated=clone();
unrelated["vision"].permission.task["frontend-*"]="ask";
assert(reviewDispatchFailures(unrelated,relayReviewAgents,plainProviderReviewAgents).length===0,"non-review partial glob was flagged");
console.log(`partial-glob review grants: ${partialGlobs.length*patternAgents.length*2} grants + ${partialGlobs.length*2+1} non-grants passed`);
'''
        )
        self.assertIn(
            "partial-glob review grants: 30 grants + 11 non-grants passed",
            result.stdout,
        )

    def test_advisor_writer_and_wildcard_scalar_shapes_fail_closed(self):
        self.assert_script(
            r'''
for (const agentName of ["vision","frontend-apply","gentle-ai-worker","general"]) {
  for (const lane of relayReviewAgents) {
    const mutated=clone();
    if (!mutated[agentName].permission) mutated[agentName].permission={};
    if (!mutated[agentName].permission.task||typeof mutated[agentName].permission.task!=="object"||Array.isArray(mutated[agentName].permission.task)) mutated[agentName].permission.task={"*":"deny"};
    mutated[agentName].permission.task[lane]="allow";
    const failures=reviewDispatchFailures(mutated,relayReviewAgents,plainProviderReviewAgents);
    const expected=`REVIEW_TASK_GRANTED_OUTSIDE_ORCHESTRATOR: ${agentName}.${lane}="allow"`;
    assert(failures.length===1&&failures[0]===expected,`${agentName}.${lane} not isolated => ${JSON.stringify(failures)}`);
  }
}
for (const agentName of ["vision","frontend-apply"]) {
  for (const value of ["allow","ask"]) {
    let mutated=clone();
    mutated[agentName].permission.task={"*":value};
    let failures=reviewDispatchFailures(mutated,relayReviewAgents,plainProviderReviewAgents);
    let expected=`REVIEW_TASK_GRANTED_OUTSIDE_ORCHESTRATOR: ${agentName}.*="${value}"`;
    assert(failures.length===1&&failures[0]===expected,`wildcard ${agentName}=${value} not isolated => ${JSON.stringify(failures)}`);
    mutated=clone();
    mutated[agentName].permission.task=value;
    failures=reviewDispatchFailures(mutated,relayReviewAgents,plainProviderReviewAgents);
    expected=`REVIEW_TASK_GRANTED_OUTSIDE_ORCHESTRATOR: ${agentName}="${value}"`;
    assert(failures.length===1&&failures[0]===expected,`scalar ${agentName}=${value} not isolated => ${JSON.stringify(failures)}`);
  }
}
for (const malformed of [[],null,42,true]) {
  const mutated=clone();
  mutated["vision"].permission.task=malformed;
  const failures=reviewDispatchFailures(mutated,relayReviewAgents,plainProviderReviewAgents);
  assert(failures.length===1&&failures[0]==="REVIEW_TASK_MAP_INVALID: vision",`malformed ${JSON.stringify(malformed)} not isolated => ${JSON.stringify(failures)}`);
}
const denied=clone();
denied["vision"].permission.task["asi-review-risk"]="deny";
assert(reviewDispatchFailures(denied,relayReviewAgents,plainProviderReviewAgents).length===0,"named deny review key treated as a grant");
console.log("advisor/writer/wildcard/scalar/malformed controls passed");
'''
        )

    def test_production_call_site_propagates_failures(self):
        call = self.call_site()
        self.assert_script(
            "const runCallSite=(deployedAgents,fail)=>{" + call + "};\n"
            'const bad=clone();\n'
            'bad["vision"].permission.task["asi-review-risk"]="allow";\n'
            "const badFailures=[];\n"
            "runCallSite(bad,(message)=>badFailures.push(message));\n"
            'assert(badFailures.length===1&&badFailures[0]===\'REVIEW_TASK_GRANTED_OUTSIDE_ORCHESTRATOR: vision.asi-review-risk="allow"\',`call site did not propagate: ${JSON.stringify(badFailures)}`);\n'
            "const goodFailures=[];\n"
            "runCallSite(clone(),(message)=>goodFailures.push(message));\n"
            'assert(goodFailures.length===0,`valid call site rejected: ${JSON.stringify(goodFailures)}`);\n'
            'console.log("production call site propagation controls passed");\n'
        )

    def test_always_pass_predicate_mutation_is_rejected(self):
        predicate = self.predicate_source()
        mutated = re.sub(r"return failures\s*\n\}", "return []\n}", predicate, count=1)
        self.assertNotEqual(mutated, predicate, "always-pass predicate mutation did not apply")
        result = self.run_script(
            r'''
const mutated=clone();
mutated["vision"].permission.task["asi-review-risk"]="allow";
const failures=reviewDispatchFailures(mutated,relayReviewAgents,plainProviderReviewAgents);
assert(failures.length===1&&failures[0]==='REVIEW_TASK_GRANTED_OUTSIDE_ORCHESTRATOR: vision.asi-review-risk="allow"',`always-pass predicate was not rejected: ${JSON.stringify(failures)}`);
''',
            predicate=mutated,
        )
        self.assertNotEqual(result.returncode, 0, "always-pass predicate satisfied the negative control")
        self.assertIn("always-pass predicate was not rejected", result.stderr + result.stdout)


class ReviewCaptureAllowPermissionTests(unittest.TestCase):
    """Q156 RED: the five ``host_review_capture_*`` grants for three agents.

    Contract demanded of the T4 verifier edit (named so the RED assertions can
    execute the real production predicates):

    - one explicit ``const <name>=[...]`` declaration carrying exactly
      ``REVIEW_CAPTURE_KEYS``, outside ``gatedHostMutations``;
    - ``hostReviewCaptureGlobalDefaultFailures(name, value)`` returns ``[]`` only
      for ``"deny"`` (a deleted/``undefined`` key fails closed);
    - ``hostReviewCaptureGrantFailures(name, agent)`` returns ``[]`` only when all
      five are ``"allow"``;
    - ``hostReviewNewGrantSweepFailures`` includes the five capture keys;
    - the relay and lens exposure loops join the allowed-list declaration.
    """

    REQUIRED_FUNCTIONS = (
        "hostReviewCaptureGlobalDefaultFailures",
        "hostReviewCaptureGrantFailures",
        "hostReviewNewGrantSweepFailures",
    )

    @classmethod
    def setUpClass(cls):
        cls.config = load_resolved_config(CONFIG_PATH)
        cls.agents = cls.config["agent"]
        cls.global_permission = cls.config["permission"]
        cls.verifier = verifier_text()

    def resolved_permission(self, name, tool):
        permission = self.agents[name].get("permission", {})
        if tool in permission:
            return permission[tool]
        return self.global_permission.get(tool)

    def production_function(self, name):
        try:
            return extract_braced_block(self.verifier, f"function {name}(")
        except ValueError as error:
            raise AssertionError(f"missing production verifier function: {name}") from error

    def exposure_line(self, marker):
        lines = [line for line in self.verifier.splitlines() if marker in line]
        self.assertEqual(len(lines), 1, f"expected exactly one {marker} sweep line")
        return lines[0]

    def run_controls(self, body):
        bun = shutil.which("bun")
        if bun is None:
            self.skipTest("Bun runtime not found on PATH; extracted verifier harness requires Bun")
        functions = "\n".join(
            self.production_function(name) for name in self.REQUIRED_FUNCTIONS
        )
        try:
            declarations = "\n".join(
                extract_declaration(self.verifier, name)
                for name in ("pmAgents", "coordinatorAgents")
            )
        except ValueError as error:
            raise AssertionError(f"missing shared verifier declaration: {error}") from error
        script = (
            "const show=(value)=>JSON.stringify(value);\n"
            "const cfgPerm=(agent,tool)=>agent?.permission?.[tool];\n"
            "const assert=(condition,message)=>{if(!condition)throw new Error(message)};\n"
            + functions
            + "\n"
            + declarations
            + "\nconst agents=" + json.dumps(self.agents) + ";\n"
            + "const gp=" + json.dumps(self.global_permission) + ";\n"
            + body.replace("__CAPTURE_KEYS__", json.dumps(list(REVIEW_CAPTURE_KEYS)))
        )
        with tempfile.TemporaryDirectory() as tmp:
            script_path = Path(tmp) / "capture-controls.ts"
            script_path.write_text(script, encoding="utf-8")
            try:
                result = subprocess.run(
                    [bun, str(script_path)],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    check=False,
                )
            except PermissionError:
                self.skipTest("sandbox policy denies child Bun processes")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_five_capture_keys_allow_for_three_agents(self):
        for name in REVIEW_CAPTURE_ALLOWED_AGENTS:
            permission = self.agents[name].get("permission", {})
            for key in REVIEW_CAPTURE_KEYS:
                with self.subTest(agent=name, tool=key):
                    self.assertIn(key, permission, f"{name} must set an explicit value for {key}")
                    self.assertEqual(permission[key], "allow")

    def test_capture_global_default_strict_deny_with_key_deletion_control(self):
        for key in REVIEW_CAPTURE_KEYS:
            with self.subTest(tool=key):
                self.assertIn(key, self.global_permission)
                self.assertEqual(self.global_permission[key], "deny")
        result = self.run_controls(
            r'''
for (const key of __CAPTURE_KEYS__) {
  assert(hostReviewCaptureGlobalDefaultFailures(key,"deny").length===0,`strict deny rejected: ${key}`);
  for (const value of ["allow","ask"]) {
    const failures=hostReviewCaptureGlobalDefaultFailures(key,value);
    assert(failures.length===1&&failures[0].startsWith(`HOST_REVIEW_CAPTURE_GLOBAL_DEFAULT_NOT_DENY: ${key}=`),`${key}=${value} not detected => ${JSON.stringify(failures)}`);
  }
  const deleted=hostReviewCaptureGlobalDefaultFailures(key,undefined);
  assert(deleted.length===1,`deleted capture key must fail closed: ${key} => ${JSON.stringify(deleted)}`);
}
console.log("capture global-default strict-deny and key-deletion controls passed");
'''
        )
        self.assertIn("capture global-default strict-deny and key-deletion controls passed", result.stdout)
        capture_allowed_name, _ = extract_capture_allowlist(self.verifier)
        strict_lines = [
            line for line in self.verifier.splitlines() if 'gp[name]!=="deny"' in line
        ]
        self.assertTrue(
            any(capture_allowed_name in line for line in strict_lines),
            "the capture allowed list must be asserted with the strict gp[name]!==\"deny\" form",
        )

    def test_no_other_agent_holds_capture_grant_with_synthetic_control(self):
        allowed = set(REVIEW_CAPTURE_ALLOWED_AGENTS)
        for name, agent in self.agents.items():
            if name in allowed:
                continue
            for key in REVIEW_CAPTURE_KEYS:
                with self.subTest(agent=name, tool=key):
                    self.assertEqual(self.global_permission.get(key), "deny")
                    self.assertEqual(self.resolved_permission(name, key), "deny")
        result = self.run_controls(
            r'''
const keys=__CAPTURE_KEYS__;
assert(hostReviewNewGrantSweepFailures(agents).length===0,`real config rejected: ${JSON.stringify(hostReviewNewGrantSweepFailures(agents))}`);
for (const key of keys) {
  for (const value of ["ask","allow"]) {
    const synthetic=`synthetic-${value}-capture-agent`;
    const failures=hostReviewNewGrantSweepFailures({[synthetic]:{permission:{[key]:value}}});
    const expected=`HOST_REVIEW_NEW_GRANT_OUTSIDE_ALLOWLIST: ${synthetic}.${key}`;
    assert(failures.length===1&&failures[0]===expected,`sweep control not isolated: ${key}=${value} => ${JSON.stringify(failures)}`);
  }
}
console.log("capture non-coordinator grant sweep controls passed");
'''
        )
        self.assertIn("capture non-coordinator grant sweep controls passed", result.stdout)

    def test_relay_and_lens_expose_none_of_capture_keys(self):
        capture_allowed_name, _ = extract_capture_allowlist(self.verifier)
        for name in RELAY_REVIEW_AGENTS + PLAIN_PROVIDER_REVIEW_AGENTS:
            permission = self.agents[name].get("permission", {})
            for key in REVIEW_CAPTURE_KEYS:
                with self.subTest(agent=name, tool=key):
                    self.assertNotIn(key, permission)
                    self.assertEqual(self.resolved_permission(name, key), "deny")
        relay_line = self.exposure_line("RELAY_TOOL_EXPOSED")
        lens_line = self.exposure_line("GENTLE_AI_V3_4_PROVIDER_TASK_TOOL_EXPOSED")
        self.assertIn(capture_allowed_name, relay_line, "relay sweep must join the capture allowed list")
        self.assertIn(capture_allowed_name, lens_line, "lens sweep must join the capture allowed list")

    def test_host_git_commit_stays_ask_positive_control(self):
        for name in REVIEW_CAPTURE_ALLOWED_AGENTS:
            with self.subTest(agent=name):
                permission = self.agents[name]["permission"]
                self.assertEqual(permission.get("host_git_commit"), "ask")

    def test_verifier_rejects_capture_reverted_to_ask_and_to_deny(self):
        result = self.run_controls(
            r'''
const keys=__CAPTURE_KEYS__;
for (const name of ["gentle-orchestrator"]) {
  assert(hostReviewCaptureGrantFailures(name,agents[name]).length===0,`real capture grant rejected: ${name} => ${JSON.stringify(hostReviewCaptureGrantFailures(name,agents[name]))}`);
  for (const key of keys) {
    for (const value of ["ask","deny"]) {
      const mutated=JSON.parse(JSON.stringify(agents));
      mutated[name].permission[key]=value;
      const failures=hostReviewCaptureGrantFailures(name,mutated[name]);
      const expected=`HOST_REVIEW_CAPTURE_NOT_ALLOW: ${name}.${key}`;
      assert(failures.length===1&&failures[0]===expected,`${name}.${key}=${value} not isolated => ${JSON.stringify(failures)}`);
    }
    const omitted=JSON.parse(JSON.stringify(agents));
    delete omitted[name].permission[key];
    const failures=hostReviewCaptureGrantFailures(name,omitted[name]);
    const expected=`HOST_REVIEW_CAPTURE_NOT_ALLOW: ${name}.${key}`;
    assert(failures.length===1&&failures[0]===expected,`${name}.${key} deletion not isolated => ${JSON.stringify(failures)}`);
  }
}
console.log("capture revert-to-ask and revert-to-deny controls passed");
'''
        )
        self.assertIn("capture revert-to-ask and revert-to-deny controls passed", result.stdout)
        wiring = [
            line
            for line in self.verifier.splitlines()
            if "hostReviewCaptureGrantFailures(" in line and "fail(" in line
        ]
        self.assertTrue(
            wiring,
            "the production verifier must fail on the capture grant predicate output",
        )

    def test_capture_allowlist_declaration_and_gated_mutation_absence(self):
        capture_allowed_name, capture_allowed = extract_capture_allowlist(self.verifier)
        self.assertEqual(set(capture_allowed), set(REVIEW_CAPTURE_KEYS))
        self.assertEqual(len(capture_allowed), len(REVIEW_CAPTURE_KEYS))
        gated = self.verifier.split("const gatedHostMutations=[", 1)[1].split("]", 1)[0]
        for key in REVIEW_CAPTURE_KEYS:
            with self.subTest(tool=key):
                self.assertNotIn(key, gated)
        for kept in (
            "host_review_pipeline_run",
            "host_review_persist",
            "host_review_validate",
            "host_review_recover",
            "host_review_acknowledge_approved",
            "host_git_commit",
        ):
            with self.subTest(kept=kept):
                self.assertIn(f'"{kept}"', gated)

    def test_non_goal_neighbors_keep_pre_edit_values(self):
        for name, expected in REVIEW_CAPTURE_NON_GOALS.items():
            permission = self.agents[name]["permission"]
            for tool, value in expected.items():
                with self.subTest(agent=name, tool=tool):
                    self.assertIn(tool, permission)
                    self.assertEqual(permission[tool], value)


if __name__ == "__main__":
    unittest.main()
