const fs=require('node:fs'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const fields={subset:{value:'unlinked'},px:{value:'640'}};
const tables=Array.from(html.matchAll(/<article id="([^"]+)">/g),m=>({id:m[1]}));
const doc={getElementById:id=>fields[id],querySelectorAll:()=>tables};
const code=html.split('<script>')[1].split('</script>')[0];
new Function('document',code)(doc);
const seen=new Set();
for(const m of html.split('<select id="subset">')[1].split('</select>')[0].matchAll(/<option value="([^"]+)"/g)){
  for(const px of ['640','960']){
    fields.subset.value=m[1]; fields.px.value=px; fields.px.onchange();
    const active=tables.filter(x=>!x.hidden);
    assert.equal(active.length,1);assert.equal(active[0].id,m[1]+'-'+px);
    seen.add(active[0].id);
  }
}
assert.equal(seen.size,12);
console.log('OK · 12 lựa chọn phạm vi và độ phân giải trên HTML');