const fs=require('node:fs'),ts=require('typescript');
for(const name of ['main.tsx','api.ts','config.ts','landing.tsx','charts.tsx','icons.tsx']){
 let source=fs.readFileSync('src/'+name,'utf8').replace(/from 'react-dom\/client'/g,"from './react-runtime.js'").replace(/from 'react'/g,"from './react-runtime.js'").replace(/from '(\.\/\w+)'/g,"from '$1.js'").replace(/import '\.\/styles\.css';/g,'').replace(/import\.meta\.env\.VITE_API_URL \|\| ''/g,"''");
 const out=ts.transpileModule(source,{compilerOptions:{jsx:ts.JsxEmit.React,target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext},reportDiagnostics:true});
 if(out.diagnostics.length){console.error(out.diagnostics);process.exit(1)}
 fs.writeFileSync('offline/'+name.replace(/\.tsx?$/,'.js'),out.outputText);
}
fs.writeFileSync('offline/styles.css',fs.readFileSync('src/styles.css','utf8').replace(/@tailwind \w+;/g,''));
console.log('Updated offline React preview');
