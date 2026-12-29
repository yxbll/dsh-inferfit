const path=require('node:path'),fs=require('node:fs')
const esbuild=require('esbuild')
const root=path.resolve(__dirname,'..')
const result=esbuild.buildSync({
 absWorkingDir:root,entryPoints:['src/app.jsx'],bundle:true,platform:'browser',format:'cjs',
 write:false,jsx:'transform',external:['react'],target:'es2022',loader:{'.css':'text'},
 define:{'process.env.NODE_ENV':'"production"'},logLevel:'error',
})
const js=result.outputFiles[0].text
const bundle="window.__ModuleLoader__.load({id:'dsh-inferfit',factory:require=>{const module={exports:{}};const exports=module.exports;\n"+js+"\nreturn module.exports},meta:()=>({})});\n"
const dest=path.join(root,'client.js')
if(process.argv.includes('--check')){
 if(fs.readFileSync(dest,'utf8').replaceAll('\r\n','\n')!==bundle) throw Error('Regenerate client.js with npm run build')
}else fs.writeFileSync(dest,bundle)
console.log('Studio Web client',Buffer.byteLength(bundle),'bytes')
