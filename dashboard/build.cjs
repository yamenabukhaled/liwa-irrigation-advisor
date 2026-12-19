// Only these assets should be served as public files. The HTML is a template.
const {mkdirSync, copyFileSync} = require('node:fs');
const {join} = require('node:path');
const out = join(__dirname, 'site');
mkdirSync(out, {recursive:true});
for (const file of ['context.jpg','liwa.jpg']) {
  copyFileSync(join(__dirname,'public',file), join(out,file));
}
