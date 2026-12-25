const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict'), vm=require('node:vm')
const source=fs.readFileSync(path.join(__dirname,'review.html'),'utf8').split('<script>')[1].split('</script>')[0]
class Element {
 constructor(){this.value=''; this.checked=false; this.children=[]; this.classList={toggle:(k,flag)=>{this.className=flag?k:''}}}
 replaceChildren(...items){this.children=items}
 append(item){this.children.push(item)}
}
const els={}
const document={createElement:()=>new Element(),getElementById:k=>els[k]??=new Element()}
const context=vm.createContext({document})
vm.runInContext(source,context,{timeout:2000})
let count=0,files=new Set()
assert.equal(els.tabs.children.length,7)
for(let i=0;i<7;i++){
 els.tabs.children[i].onclick()
 const n=Number(els.idx.textContent.split('/')[1])
 for(let j=0;j<n;j++){
  assert.equal(els.idx.textContent,(j+1)+' / '+n)
  assert.ok(els.pics.children.length)
  for(const fig of els.pics.children){
   const file=path.resolve(__dirname,fig.innerHTML.match(/src="([^"]+)"/)[1])
   assert.ok(fs.existsSync(file));files.add(file)
   assert.ok(!fig.innerHTML.includes('NaN'))
  }
  els.next.onclick();count++
 }
 assert.equal(els.idx.textContent,'1 / '+n)
}
els.tabs.children[0].onclick()
els.search.value='A00157';els.search.oninput()
assert.equal(els.idx.textContent,'1 / 1')
els.search.value='no result';els.search.oninput()
assert.equal(els.pics.children.length,0)
els.search.value='';els.search.oninput()
els.prev.onclick();assert.equal(els.idx.textContent,'32 / 32')
els.box.checked=false;els.box.onchange();assert.equal(els.pics.className,'hide')
assert.equal(count,195)
console.log('Offline JS test passed',count,'cards',files.size,'unique files')
