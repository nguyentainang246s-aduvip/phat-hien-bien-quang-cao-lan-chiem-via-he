const fs=require('node:fs'),assert=require('node:assert/strict');
const page=fs.readFileSync(__dirname+'/index.html','utf8');
const el={},doc={getElementById(id){return el[id]??={value:id==="hz"?"2":"gt",querySelector:()=>null,querySelectorAll:()=>[]}}};
const test=`
let n=0;
for(const role of ["gt","regression"])for(const hz of ["2","8"])for(const model of Object.keys(names).slice(0,4)){
 $("role").value=role;$("hz").value=hz;$("model").value=model;draw();
 current.forEach((r,i)=>{
   inspect(i);n++;
   assert($("name").textContent.includes(r.ref));
   assert(!$("detail").innerHTML.includes("undefined"));
   assert($("detail").innerHTML.includes('class="pivot"'));
   assert.equal($("detail").innerHTML.split("</tr>").length-2,Number(r.steps));
 });
}
assert.equal(n,55);
`;
new Function("document","assert",page.split("<script>")[1].split("</script>")[0]+test)(doc,assert);
console.log("OK · JS · 16 filter combinations · 55 case tables");
