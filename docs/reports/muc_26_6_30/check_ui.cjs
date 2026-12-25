const fs=require('node:fs'),assert=require('node:assert/strict');
const elements={},document={getElementById(id){return elements[id]??={value:id==="pos"?"5":"",checked:true,setAttribute(){},querySelectorAll(){return []}}}};
const source=fs.readFileSync(process.argv[2],"utf8").split("<script>")[1].split("</script>")[0];
new Function("document","assert",source + `
for(const h of [2,8]) {
 draw(h);
 for(const m of keys)for(let i=0;i<13;i++){
  $("model").value=m;$("pos").value=i;moment();
  assert($("frame").innerHTML.includes("data:image/jpeg;base64,/9j/"));
  assert(!$("frame").innerHTML.includes("undefined"));
 }
 for(const r of rows(D.items))if(r.verdict==="FN")showLabel(r.ref);
 $("fp").onclick();assert($("detail").textContent.includes("videotest6"));
 for(const id of ["matrix","gt","byclip","byreg","reg","trucks","saved"]) {
   assert($(id).innerHTML.includes("table"));
   assert(!/undefined|NaN/.test($(id).innerHTML));
 }
}
`)(document,assert);
console.log("OK · JS · 104 mốc tương tác, hai nhịp, các bảng, từng FN và FP");