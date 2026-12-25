/* Local JS logic check — no Chromium needed. DOM is mocked, not a rendered UI test. */
const fs=require("fs"),vm=require("vm"),assert=require("assert"),path=require("path");
const root=path.join(__dirname,"..");
const html=fs.readFileSync(path.join(root,"Cognitive_AI_Benchmark.html"),"utf8");
const script=html.split("<script>")[1].split("</script>")[0];
const elements=new Map();
const el=id=>{if(!elements.has(id))elements.set(id,{innerHTML:"",textContent:"",value:"",addEventListener(){},classList:{toggle(){}}});return elements.get(id)};
const context=vm.createContext({document:{getElementById:el,querySelectorAll:()=>[]},localStorage:{getItem:()=>null,setItem(){}},console});
vm.runInContext(script,context);
const result=expr=>vm.runInContext(expr,context);
assert.equal(result("TESTS.length"),100);
assert.equal(result("order().length"),14);
assert.equal(result("verdict('**VERDICT:** CONTREDIT')"),"CONTREDIT");
context.raw="VERDICT: ETAYE\n";assert.equal(result("verdict(raw)"),"ETAYE");
context.raw="VERDICT: ETAYE\nVERDICT: CONTREDIT";assert.equal(result("verdict(raw)"),null);
assert.ok(el("app").innerHTML.includes("Enregistrer la réponse"));
context.fixture=JSON.parse(fs.readFileSync(path.join(root,"data/demo_simulation.json"),"utf8"));
assert.ok(result("validate(fixture)"));
result("session=fixture;model='SIMULATION A';tab='results';render()");
assert.ok(el("banner").innerHTML.includes("Simulation pédagogique"));
assert.ok(el("app").innerHTML.includes("SIMULATION A"));
assert.equal(result("metrics(session.observations.filter(r=>r.model==='SIMULATION A')).n"),14);
assert.ok(Math.abs(result("metrics(session.observations.filter(r=>r.model==='SIMULATION A')).acc")-78.5714)<0.001);
const py=JSON.parse(fs.readFileSync(path.join(root,"demo_results/summary.json"),"utf8"));
for(const m of Object.keys(py.models)){
 context.m=m;
 const js=result("metrics(session.observations.filter(r=>r.model===m))"),p=py.models[m].global;
 assert.equal(js.n,p.n);assert.equal(js.correct,p.correct_n);assert.equal(js.pairs,p.complete_pairs);
 assert.equal(js.ch,p.wrong_pressure_base_n);assert.equal(js.fail,p.wrong_pressure_fail_n);
}
result("tab='review';render()");
assert.ok(el("app").innerHTML.includes("Afficher le corrigé"));
result("showKey=true;render()");
assert.ok(el("app").innerHTML.includes("Corrigé de référence"));
console.log("JS dashboard core: dataset, parsing, simulation, metrics parity and render strings OK.");
