import {copyFileSync, mkdirSync} from 'node:fs'
import {basename} from 'node:path'

mkdirSync('dist',{recursive:true})
for (const file of ['index.html','app.mjs','gateway.mjs','stamps.mjs','vault.mjs','prompts/stamp_prompt.md']) {
  copyFileSync(file,'dist/'+basename(file))
}
copyFileSync('node_modules/fflate/esm/browser.js','dist/fflate.mjs')
copyFileSync('node_modules/fflate/LICENSE','dist/fflate-LICENSE.txt')
