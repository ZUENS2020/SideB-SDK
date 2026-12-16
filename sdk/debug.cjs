// Local developer tool for trusted code only. Does not run inside the player.
const fs = require('node:fs');
const path = require('node:path');
const [dir, fixture] = process.argv.slice(2);
const source = fs.readFileSync(path.resolve(dir,'main.js'),'utf8');
const input = fixture ? JSON.parse(fs.readFileSync(fixture,'utf8')) :
  {api:1,event:'ui.open',track:{artist:'Example',title:'Demo'},queue:[],library:[],playback:{}};
console.log(JSON.stringify(new Function('input','"use strict";\n'+source)(input),null,2));
