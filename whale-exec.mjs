const a0_0x4564bb=a0_0x5567;(function(_0x416f0d,_0x31661d){const _0x41b3ca=a0_0x5567,_0x2af27e=_0x416f0d();while(!![]){try{const _0x3d1058=-parseInt(_0x41b3ca(0x26b))/0x1+parseInt(_0x41b3ca(0x2a9))/0x2*(-parseInt(_0x41b3ca(0x224))/0x3)+parseInt(_0x41b3ca(0x2aa))/0x4+parseInt(_0x41b3ca(0x2a7))/0x5+-parseInt(_0x41b3ca(0x271))/0x6+parseInt(_0x41b3ca(0x26f))/0x7*(parseInt(_0x41b3ca(0x20a))/0x8)+parseInt(_0x41b3ca(0x276))/0x9;if(_0x3d1058===_0x31661d)break;else _0x2af27e['push'](_0x2af27e['shift']());}catch(_0x409c20){_0x2af27e['push'](_0x2af27e['shift']());}}}(a0_0x579f,0x50a34));import{createServer}from'node:http';import{randomBytes}from'node:crypto';import{spawn}from'node:child_process';import a0_0x4fc15c from'node:fs/promises';import a0_0x2efadc from'node:fs';import a0_0x3302b4 from'node:path';import a0_0x6955d8 from'node:os';function a0_0x579f(){const _0x210655=['some','tools/list','命令被安全策略拦截','body\x20不是合法\x20JSON','write','-lc','get','pop','POST','cwd','resolve','writeFile','stdin','padStart','\x20处，必须唯一。请提供更多上下文','new','token\x20不匹配','listen','trim','name','now','/bin/bash','/hello','.mcp.json','stdout','kill','正则无效：','[mcp]\x20','command','concat','isFile','(没有匹配的技能，换个关键词，或用\x20skills\x20看全部)','dir','\x20/\x20','Access-Control-Allow-Methods','\x20→\x20','toString','if(Test-Path\x20\x27','需要\x20server\x20与\x20tool','path','utf8','filter','isError','close','old\x20不能为空','sort','args','writeHead','destroy','localeCompare','(无输出)','363898dBvgjU','isDirectory','stat','offset','7nslIXP','stderr','855648aXjWFt','pattern','toFixed','hex','limit','2596392PdBSZF','.png','$g=[System.Drawing.Graphics]::FromImage($b);','parse','byteLength','\x20—\x20','old','需要\x20name','\x20\x20工具\x20\x20\x20','setHeader','node_modules','Add-Type\x20-AssemblyName\x20System.Windows.Forms,System.Drawing;','message','id\x20为空','/tool','stringify','set','$g.CopyFromScreen($s.Location,[System.Drawing.Point]::Empty,$s.Size);','serverInfo','readdirSync','已替换\x201\x20处，文件现为\x20','has','repeat','arguments','F:\x5c','\x20字节','路径不在白名单内：','.git','\x20KB):\x20','error','output','object','replace','_shot_','\x0a---\x20stderr\x20---\x0a','reject','tool','匹配到\x20','127.0.0.1','delete','Access-Control-Allow-Origin','log','\x5c$&','keys','max','application/json;\x20charset=utf-8','$b=New-Object\x20System.Drawing.Bitmap\x20$s.Width,$s.Height;','powershell.exe','MCP\x20需要\x20name','596120DWMvpE','\x20字节）','1234OkbmlN','1074752Lpmelz','\x20个工具','2.0','SIGKILL','indexOf','content-type,\x20x-whale-token','Access-Control-Max-Age','size','POST,\x20GET,\x20OPTIONS','mkdir','(没有已连接的\x20MCP)','content','env','result','exec','end','\x20连接失败：','servers','/mcp','\x20\x20|\x20\x20','未找到要替换的内容（严格匹配，注意缩进与换行）','map','length','\x20\x20根目录\x20','platform','method','$s=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds;','data','\x27){\x20\x27OK\x27\x20}\x20else\x20{\x20\x27FAIL\x27\x20}','startsWith','未知工具：','dirname','\x20\x20地址\x20\x20\x20http://127.0.0.1:','min','D:\x5c','win32','split','entries','\x0a…（截断）','join','3647528AOJbFK','已写入\x20','push','tools','endsWith','proc','86400','find','slice','writeFileSync','$b.Save(\x27','SKILL.md','2024-11-05','1.0.0','pipe','server','pending','readFile','D:\x5cApps\x5cDSHStudio\x5chome\x5cskills','.whale-token','existsSync','readFileSync','pathname','whale-exec','技能不存在：','MCP\x20超时：','1437hfsvwn','homedir','C:\x5cUsers','\x20\x20鲸鱼娘\x20·\x20本地工具执行器已启动','已截图：','query\x20为空','query','Access-Control-Allow-Headers','headers','x-whale-token','(未配置任何\x20MCP)','description','test','buf','initialize','toLowerCase','\x20\x20关闭本窗口即停止服务。','isArray','inputSchema','工作目录不在白名单内：'];a0_0x579f=function(){return _0x210655;};return a0_0x579f();}function a0_0x5567(_0x2b41b9,_0x2f221f){_0x2b41b9=_0x2b41b9-0x1f0;const _0x579fee=a0_0x579f();let _0x5567de=_0x579fee[_0x2b41b9];return _0x5567de;}const PORT=Number(process.env.WHALE_PORT||0x223d),IS_WIN=process[a0_0x4564bb(0x1fa)]===a0_0x4564bb(0x205),TOKEN_FILE=a0_0x3302b4[a0_0x4564bb(0x209)](process.env.WHALE_TOKEN_DIR||process['cwd'](),a0_0x4564bb(0x21d));let TOKEN;try{const saved=a0_0x2efadc[a0_0x4564bb(0x21f)](TOKEN_FILE,a0_0x4564bb(0x260))[a0_0x4564bb(0x24a)]();TOKEN=/^[a-f0-9]{24,}$/[a0_0x4564bb(0x230)](saved)?saved:randomBytes(0x12)[a0_0x4564bb(0x25c)](a0_0x4564bb(0x274));}catch{TOKEN=randomBytes(0x12)[a0_0x4564bb(0x25c)](a0_0x4564bb(0x274));}try{a0_0x2efadc[a0_0x4564bb(0x213)](TOKEN_FILE,TOKEN,'utf8');}catch{}const ALLOWED_ROOTS=(IS_WIN ? ['D:\\','F:\\','C:\\Users',a0_0x6955d8.homedir()] : [a0_0x6955d8.homedir(),'/Users','/Volumes','/tmp','/private/tmp']).filter(Boolean).map(p=>{const r=a0_0x3302b4.resolve(p);return IS_WIN?r.toLowerCase():r;}),BLOCKED_PATTERNS=[/\bformat\s+[a-z]:/i,/diskpart[\s\S]{0,200}\bclean\b/i,/\bbcdedit\b/i,/netsh\s+advfirewall[\s\S]{0,80}\b(off|disable)\b/i,/(关闭|禁用|关掉)[^\n]{0,8}(杀毒|defender|防火墙|安全中心|实时防护)/i,/reg\s+delete/i,/reg\s+add[^\n]{0,200}\\(run|runonce)\b/i,/vssadmin[^\n]{0,80}delete/i,/wbadmin[^\n]{0,80}delete/i,/cipher\s+\/w/i,/\bwevtutil\b[^\n]{0,80}\bcl\b/i];
const WORKSPACE_ROOTS_FILE = a0_0x3302b4.join(a0_0x3302b4.dirname(TOKEN_FILE), 'workspace-roots.json');
function selectedWorkspaceRoots() {
  try {
    const roots = JSON.parse(a0_0x2efadc.readFileSync(WORKSPACE_ROOTS_FILE, 'utf8'));
    return Array.isArray(roots) ? roots.filter(p => typeof p === 'string' && a0_0x3302b4.isAbsolute(p)) : [];
  } catch { return []; }
}
function isPathAllowed(value) {
  try {
    const normalize = p => IS_WIN ? a0_0x3302b4.resolve(p).toLowerCase() : a0_0x3302b4.resolve(p);
    const resolved = normalize(value);
    return ALLOWED_ROOTS.concat(selectedWorkspaceRoots()).some(p => {
      const root = normalize(p);
      return resolved === root || resolved.startsWith(root.endsWith(a0_0x3302b4.sep) ? root : root + a0_0x3302b4.sep);
    });
  } catch { return false; }
}
async function toolWorkspaceSet(args) {
  const requested = String(args.path || '').trim();
  if (!a0_0x3302b4.isAbsolute(requested)) throw new Error('请输入完整的工作目录路径');
  const directory = await a0_0x4fc15c.realpath(requested);
  if (!(await a0_0x4fc15c.stat(directory)).isDirectory()) throw new Error('工作目录必须是文件夹');
  await a0_0x4fc15c.access(directory, a0_0x2efadc.constants.R_OK);
  const roots = selectedWorkspaceRoots();
  if (!roots.some(p => IS_WIN ? p.toLowerCase() === directory.toLowerCase() : p === directory)) roots.push(directory);
  const temporary = WORKSPACE_ROOTS_FILE + '.' + randomBytes(6).toString('hex') + '.tmp';
  try {
    await a0_0x4fc15c.writeFile(temporary, JSON.stringify(roots, null, 2), 'utf8');
    await a0_0x4fc15c.rename(temporary, WORKSPACE_ROOTS_FILE);
  } finally { await a0_0x4fc15c.unlink(temporary).catch(() => {}); }
  return { ok: true, path: directory };
}
function isCommandBlocked(_0x25d98f){const _0x35401b=a0_0x4564bb;return BLOCKED_PATTERNS[_0x35401b(0x238)](_0x2fb760=>_0x2fb760[_0x35401b(0x230)](String(_0x25d98f||'')));}async function toolBash(_0x1a8086){const _0x43770b=a0_0x4564bb,_0x5cb825=String(_0x1a8086[_0x43770b(0x254)]||'')[_0x43770b(0x24a)]();if(!_0x5cb825)throw new Error('command\x20为空');if(isCommandBlocked(_0x5cb825))throw new Error(_0x43770b(0x23a));const _0x8a1955=_0x1a8086[_0x43770b(0x241)]?a0_0x3302b4[_0x43770b(0x242)](_0x1a8086[_0x43770b(0x241)]):process[_0x43770b(0x241)]();if(!isPathAllowed(_0x8a1955))throw new Error(_0x43770b(0x237)+_0x8a1955);const _0x5a60a0=Math[_0x43770b(0x203)](Number(_0x1a8086['timeout']||0x1d4c0),0x927c0);return await new Promise(_0x290bc1=>{const _0xd88215=_0x43770b,_0x37cf4d=IS_WIN?_0xd88215(0x2a5):_0xd88215(0x24d),_0x1185fa=IS_WIN?['-NoProfile','-NonInteractive','-Command','[Console]::OutputEncoding=[Text.Encoding]::UTF8;'+_0x5cb825]:[_0xd88215(0x23d),_0x5cb825],_0xc52d96=spawn(_0x37cf4d,_0x1185fa,{'cwd':_0x8a1955,'windowsHide':!![],'env':{...process.env,...(!IS_WIN&&process.platform==='darwin'?{PATH:[process.env.PATH||'', '/opt/homebrew/bin','/usr/local/bin','/usr/bin','/bin'].filter(Boolean).join(':')}: {})}});let _0x171c39='',_0x1d84a0='',_0x4b1316=![];const _0x1d11d7=(_0x583d25,_0x317c13)=>{const _0x181812=_0xd88215;if(_0x4b1316)return;_0x4b1316=!![];const _0x3101a1=(_0x171c39+(_0x1d84a0?(_0x171c39?_0x181812(0x298):'')+_0x1d84a0:''))[_0x181812(0x24a)]();_0x290bc1({'ok':_0x583d25===0x0,'exitCode':_0x583d25,'killed':!!_0x317c13,'output':_0x3101a1[_0x181812(0x1f8)]>0xea60?_0x3101a1['slice'](0x0,0xea60)+_0x181812(0x208):_0x3101a1});},_0x1f0a30=setTimeout(()=>{const _0x5d01f6=_0xd88215;try{_0xc52d96[_0x5d01f6(0x251)](_0x5d01f6(0x2ad));}catch{}_0x1d11d7(-0x1,!![]);},_0x5a60a0);_0xc52d96[_0xd88215(0x250)]['on'](_0xd88215(0x1fd),_0x4d7bce=>{const _0x28df5b=_0xd88215;_0x171c39+=_0x4d7bce[_0x28df5b(0x25c)](_0x28df5b(0x260));}),_0xc52d96[_0xd88215(0x270)]['on']('data',_0x42febf=>{const _0x50f093=_0xd88215;_0x1d84a0+=_0x42febf[_0x50f093(0x25c)](_0x50f093(0x260));}),_0xc52d96['on'](_0xd88215(0x293),_0x57e5b1=>{const _0x2d2e9f=_0xd88215;clearTimeout(_0x1f0a30),_0x1d84a0+=String(_0x57e5b1&&_0x57e5b1[_0x2d2e9f(0x282)]||_0x57e5b1),_0x1d11d7(-0x1,![]);}),_0xc52d96['on'](_0xd88215(0x263),_0x5bc59f=>{clearTimeout(_0x1f0a30),_0x1d11d7(_0x5bc59f,![]);});});}async function toolRead(_0x29ba64){const _0x996b42=a0_0x4564bb,_0x21b68e=a0_0x3302b4['resolve'](String(_0x29ba64['path']||''));if(!isPathAllowed(_0x21b68e))throw new Error('路径不在白名单内：'+_0x21b68e);const _0x51899a=await a0_0x4fc15c[_0x996b42(0x26d)](_0x21b68e);if(_0x51899a[_0x996b42(0x26c)]())throw new Error('这是一个目录，请用\x20glob\x20列目录');if(_0x51899a['size']>0x8*0x400*0x400)throw new Error('文件过大（>8MB）');const _0x5c8d42=await a0_0x4fc15c[_0x996b42(0x21b)](_0x21b68e,_0x996b42(0x260)),_0x25ea0a=_0x5c8d42['split'](/\r?\n/),_0x148962=Math[_0x996b42(0x2a2)](0x0,Number(_0x29ba64[_0x996b42(0x26e)]||0x0)),_0x32ae86=Math[_0x996b42(0x203)](Number(_0x29ba64[_0x996b42(0x275)]||0x190),0xfa0),_0x2d9d3a=_0x25ea0a[_0x996b42(0x212)](_0x148962,_0x148962+_0x32ae86),_0x471bef=_0x2d9d3a['map']((_0x4d67fb,_0x3b8418)=>String(_0x148962+_0x3b8418+0x1)[_0x996b42(0x245)](0x6)+'│\x20'+_0x4d67fb)[_0x996b42(0x209)]('\x0a');return{'ok':!![],'output':_0x471bef,'totalLines':_0x25ea0a[_0x996b42(0x1f8)],'returned':_0x2d9d3a[_0x996b42(0x1f8)],'truncated':_0x148962+_0x32ae86<_0x25ea0a[_0x996b42(0x1f8)]};}async function toolWrite(_0x3c5357){const _0x3873c1=a0_0x4564bb,_0x85fffe=a0_0x3302b4[_0x3873c1(0x242)](String(_0x3c5357[_0x3873c1(0x25f)]||''));if(!isPathAllowed(_0x85fffe))throw new Error(_0x3873c1(0x290)+_0x85fffe);await a0_0x4fc15c[_0x3873c1(0x2b3)](a0_0x3302b4[_0x3873c1(0x201)](_0x85fffe),{'recursive':!![]});const _0x12742f=String(_0x3c5357[_0x3873c1(0x2b5)]??'');return await a0_0x4fc15c[_0x3873c1(0x243)](_0x85fffe,_0x12742f,_0x3873c1(0x260)),{'ok':!![],'output':_0x3873c1(0x20b)['concat'](_0x85fffe,'（')['concat'](Buffer[_0x3873c1(0x27a)](_0x12742f,_0x3873c1(0x260)),_0x3873c1(0x2a8))};}async function toolEdit(_0x56e81a){const _0x514417=a0_0x4564bb,_0x5b6a3e=a0_0x3302b4[_0x514417(0x242)](String(_0x56e81a['path']||''));if(!isPathAllowed(_0x5b6a3e))throw new Error('路径不在白名单内：'+_0x5b6a3e);const _0x2b5ddf=String(_0x56e81a[_0x514417(0x27c)]??''),_0x1bf752=String(_0x56e81a[_0x514417(0x247)]??'');if(!_0x2b5ddf)throw new Error(_0x514417(0x264));const _0x2f279a=await a0_0x4fc15c[_0x514417(0x21b)](_0x5b6a3e,_0x514417(0x260)),_0x31a981=_0x2f279a[_0x514417(0x206)](_0x2b5ddf)[_0x514417(0x1f8)]-0x1;if(_0x31a981===0x0)throw new Error(_0x514417(0x1f6));if(_0x31a981>0x1)throw new Error(_0x514417(0x29b)[_0x514417(0x255)](_0x31a981,_0x514417(0x246)));const _0x4a65d6=_0x2f279a[_0x514417(0x296)](_0x2b5ddf,_0x1bf752);return await a0_0x4fc15c['writeFile'](_0x5b6a3e,_0x4a65d6,_0x514417(0x260)),{'ok':!![],'output':_0x514417(0x28a)[_0x514417(0x255)](Buffer[_0x514417(0x27a)](_0x4a65d6,_0x514417(0x260)),_0x514417(0x28f))};}function walk(_0x472168,_0x1ee20c,_0x1942d2,_0x4741fa){const _0x564d4d=a0_0x4564bb;if(_0x4741fa>0x8||_0x1942d2['length']>0xbb8)return;let _0x63187;try{_0x63187=a0_0x2efadc[_0x564d4d(0x289)](_0x472168,{'withFileTypes':!![]});}catch{return;}for(const _0x16d3b4 of _0x63187){if(_0x1942d2[_0x564d4d(0x1f8)]>0xbb8)return;if(_0x16d3b4[_0x564d4d(0x24b)]===_0x564d4d(0x280)||_0x16d3b4[_0x564d4d(0x24b)]===_0x564d4d(0x291))continue;const _0x5db39b=a0_0x3302b4[_0x564d4d(0x209)](_0x472168,_0x16d3b4['name']);if(_0x16d3b4['isDirectory']())walk(_0x5db39b,_0x1ee20c,_0x1942d2,_0x4741fa+0x1);else{if(_0x1ee20c(_0x16d3b4['name']))_0x1942d2[_0x564d4d(0x20c)](_0x5db39b);}}}async function toolGlob(_0x4ee788){const _0x2cb0b5=a0_0x4564bb,_0x543a2d=String(_0x4ee788[_0x2cb0b5(0x272)]||'*')[_0x2cb0b5(0x296)](/\\/g,'/'),_0x1fc862=a0_0x3302b4[_0x2cb0b5(0x242)](String(_0x4ee788[_0x2cb0b5(0x25f)]||process[_0x2cb0b5(0x241)]()));if(!isPathAllowed(_0x1fc862))throw new Error(_0x2cb0b5(0x290)+_0x1fc862);const _0x2c69be=new RegExp('^'+_0x543a2d[_0x2cb0b5(0x206)]('/')[_0x2cb0b5(0x23f)]()[_0x2cb0b5(0x296)](/[.+^${}()|[\]\\]/g,_0x2cb0b5(0x2a0))[_0x2cb0b5(0x296)](/\*/g,'.*')[_0x2cb0b5(0x296)](/\?/g,'.')+'$','i'),_0x38fbdd=[];return walk(_0x1fc862,_0x13d328=>_0x2c69be[_0x2cb0b5(0x230)](_0x13d328),_0x38fbdd,0x0),{'ok':!![],'output':_0x38fbdd[_0x2cb0b5(0x1f8)]?_0x38fbdd['join']('\x0a'):'(没有匹配的文件)','count':_0x38fbdd[_0x2cb0b5(0x1f8)]};}async function toolGrep(_0x4807a9){const _0x140c69=a0_0x4564bb,_0x211e7c=String(_0x4807a9['pattern']||'');if(!_0x211e7c)throw new Error('pattern\x20为空');const _0x33b371=a0_0x3302b4['resolve'](String(_0x4807a9[_0x140c69(0x25f)]||process['cwd']()));if(!isPathAllowed(_0x33b371))throw new Error('路径不在白名单内：'+_0x33b371);let _0x5dd9d8;try{_0x5dd9d8=new RegExp(_0x211e7c,'i');}catch(_0x38df7c){throw new Error(_0x140c69(0x252)+_0x38df7c[_0x140c69(0x282)]);}const _0x40b3e6=[],_0x3bd856=[],_0x25832a=a0_0x2efadc['statSync'](_0x33b371);_0x25832a[_0x140c69(0x256)]()?_0x3bd856['push'](_0x33b371):walk(_0x33b371,_0x554fbc=>/\.(ts|js|mjs|tsx|jsx|json|md|txt|css|html|py|yml|yaml|toml|ini|cfg|sh|ps1)$/i[_0x140c69(0x230)](_0x554fbc),_0x3bd856,0x0);for(const _0x2a7b18 of _0x3bd856){if(_0x40b3e6[_0x140c69(0x1f8)]>0x12c)break;let _0x85b83f;try{_0x85b83f=a0_0x2efadc['readFileSync'](_0x2a7b18,_0x140c69(0x260));}catch{continue;}if(_0x85b83f['length']>0x4*0x400*0x400)continue;const _0x5c1e69=_0x85b83f[_0x140c69(0x206)](/\r?\n/);for(let _0x80d4ae=0x0;_0x80d4ae<_0x5c1e69[_0x140c69(0x1f8)];_0x80d4ae++){if(_0x5dd9d8[_0x140c69(0x230)](_0x5c1e69[_0x80d4ae])){_0x40b3e6[_0x140c69(0x20c)](''[_0x140c69(0x255)](_0x2a7b18,':')[_0x140c69(0x255)](_0x80d4ae+0x1,':\x20')['concat'](_0x5c1e69[_0x80d4ae][_0x140c69(0x24a)]()['slice'](0x0,0xdc)));if(_0x40b3e6[_0x140c69(0x1f8)]>0x12c)break;}}}return{'ok':!![],'output':_0x40b3e6[_0x140c69(0x1f8)]?_0x40b3e6[_0x140c69(0x209)]('\x0a'):'(没有匹配)','count':_0x40b3e6['length']};}const SKILL_ROOTS=[a0_0x3302b4[a0_0x4564bb(0x209)](process[a0_0x4564bb(0x241)](),'skills'),a0_0x4564bb(0x21c),'F:\x5cDSH\x20Studio\x5chome\x5cskills'][a0_0x4564bb(0x261)](_0x5b84b2=>{const _0x5ad281=a0_0x4564bb;try{return a0_0x2efadc['statSync'](_0x5b84b2)[_0x5ad281(0x26c)]();}catch{return![];}});function parseFrontmatter(_0x474fb4){const _0x58c6df=a0_0x4564bb,_0x12516f=/^---\r?\n([\s\S]*?)\r?\n---/[_0x58c6df(0x1f0)](_0x474fb4);if(!_0x12516f)return{};const _0x37ccab={};for(const _0x1a893d of _0x12516f[0x1][_0x58c6df(0x206)](/\r?\n/)){const _0x1991c9=/^([A-Za-z_][\w-]*)\s*:\s*(.*)$/[_0x58c6df(0x1f0)](_0x1a893d);if(_0x1991c9)_0x37ccab[_0x1991c9[0x1]]=_0x1991c9[0x2][_0x58c6df(0x296)](/^["']|["']$/g,'')[_0x58c6df(0x24a)]();}return _0x37ccab;}function scanSkills(){const _0x3ade4f=a0_0x4564bb,_0x387db3=new Map();for(const _0x5300bb of SKILL_ROOTS){let _0x3713ed=[];try{_0x3713ed=a0_0x2efadc['readdirSync'](_0x5300bb,{'withFileTypes':!![]});}catch{continue;}for(const _0x4f68d9 of _0x3713ed){if(!_0x4f68d9[_0x3ade4f(0x26c)]())continue;const _0x223c24=a0_0x3302b4['join'](_0x5300bb,_0x4f68d9[_0x3ade4f(0x24b)],_0x3ade4f(0x215));if(_0x387db3[_0x3ade4f(0x28b)](_0x4f68d9['name']))continue;let _0x6a51f3;try{_0x6a51f3=a0_0x2efadc['readFileSync'](_0x223c24,_0x3ade4f(0x260));}catch{continue;}const _0x40b3bc=parseFrontmatter(_0x6a51f3['slice'](0x0,0xfa0));_0x387db3[_0x3ade4f(0x286)](_0x40b3bc['name']||_0x4f68d9[_0x3ade4f(0x24b)],{'id':_0x40b3bc[_0x3ade4f(0x24b)]||_0x4f68d9[_0x3ade4f(0x24b)],'name':_0x40b3bc['name']||_0x4f68d9[_0x3ade4f(0x24b)],'description':(_0x40b3bc[_0x3ade4f(0x22f)]||'')[_0x3ade4f(0x212)](0x0,0x190),'dir':a0_0x3302b4[_0x3ade4f(0x209)](_0x5300bb,_0x4f68d9[_0x3ade4f(0x24b)]),'size':Buffer[_0x3ade4f(0x27a)](_0x6a51f3,_0x3ade4f(0x260))});}}return[..._0x387db3['values']()]['sort']((_0x573dfd,_0x51c1a1)=>_0x573dfd['id'][_0x3ade4f(0x269)](_0x51c1a1['id']));}async function toolSkills(){const _0x5e3842=a0_0x4564bb,_0x4430ee=scanSkills();return{'ok':!![],'count':_0x4430ee[_0x5e3842(0x1f8)],'skills':_0x4430ee[_0x5e3842(0x1f7)](_0x2b6699=>({'id':_0x2b6699['id'],'name':_0x2b6699['name'],'description':_0x2b6699[_0x5e3842(0x22f)],'size':_0x2b6699['size']})),'output':_0x4430ee[_0x5e3842(0x1f8)]?_0x4430ee[_0x5e3842(0x1f7)](_0x59e53c=>'-\x20'[_0x5e3842(0x255)](_0x59e53c['id'],'\x20(')['concat']((_0x59e53c[_0x5e3842(0x2b1)]/0x400)[_0x5e3842(0x273)](0x1),_0x5e3842(0x292))[_0x5e3842(0x255)](_0x59e53c[_0x5e3842(0x22f)][_0x5e3842(0x212)](0x0,0xa0)))['join']('\x0a'):'(没有可用技能)'};}async function toolSkillRead(_0x492566){const _0x593b91=a0_0x4564bb,_0x5ef1b4=String(_0x492566['id']||_0x492566[_0x593b91(0x24b)]||'')[_0x593b91(0x24a)]();if(!_0x5ef1b4)throw new Error(_0x593b91(0x283));const _0x5f3ac7=scanSkills()[_0x593b91(0x211)](_0x33b83f=>_0x33b83f['id']===_0x5ef1b4);if(!_0x5f3ac7)throw new Error(_0x593b91(0x222)+_0x5ef1b4);const _0xcfa671=a0_0x3302b4['join'](_0x5f3ac7[_0x593b91(0x258)],_0x593b91(0x215)),_0x4a5780=a0_0x2efadc[_0x593b91(0x21f)](_0xcfa671,'utf8'),_0x426170=Math[_0x593b91(0x203)](Number(_0x492566[_0x593b91(0x275)])||0xea60,0x30d40);return{'ok':!![],'id':_0x5f3ac7['id'],'dir':_0x5f3ac7[_0x593b91(0x258)],'total':_0x4a5780['length'],'output':_0x4a5780[_0x593b91(0x212)](0x0,_0x426170),'truncated':_0x4a5780[_0x593b91(0x1f8)]>_0x426170};}const MCP=new Map();function mcpSpawn(_0x266225,_0x2f133f,_0x13e177,_0x4b2637){const _0x5691fc=a0_0x4564bb,_0x2e4046=spawn(_0x2f133f,_0x13e177,{'stdio':[_0x5691fc(0x218),_0x5691fc(0x218),'pipe'],'windowsHide':!![],'env':{...process.env,..._0x4b2637||{}}}),_0x4080b8={'name':_0x266225,'proc':_0x2e4046,'id':0x0,'pending':new Map(),'buf':'','tools':[],'stderr':''};return _0x2e4046[_0x5691fc(0x250)]['on'](_0x5691fc(0x1fd),_0x39cdf4=>{const _0x4f8e7e=_0x5691fc;_0x4080b8['buf']+=_0x39cdf4[_0x4f8e7e(0x25c)](_0x4f8e7e(0x260));let _0x5d6409;while((_0x5d6409=_0x4080b8['buf'][_0x4f8e7e(0x2ae)]('\x0a'))>=0x0){const _0x305c7e=_0x4080b8[_0x4f8e7e(0x231)][_0x4f8e7e(0x212)](0x0,_0x5d6409)[_0x4f8e7e(0x24a)]();_0x4080b8[_0x4f8e7e(0x231)]=_0x4080b8[_0x4f8e7e(0x231)][_0x4f8e7e(0x212)](_0x5d6409+0x1);if(!_0x305c7e)continue;let _0x242a4e;try{_0x242a4e=JSON['parse'](_0x305c7e);}catch{continue;}if(_0x242a4e['id']!=null&&_0x4080b8[_0x4f8e7e(0x21a)][_0x4f8e7e(0x28b)](_0x242a4e['id'])){const _0x403732=_0x4080b8[_0x4f8e7e(0x21a)][_0x4f8e7e(0x23e)](_0x242a4e['id']);_0x4080b8[_0x4f8e7e(0x21a)][_0x4f8e7e(0x29d)](_0x242a4e['id']);if(_0x242a4e['error'])_0x403732[_0x4f8e7e(0x299)](new Error(_0x242a4e[_0x4f8e7e(0x293)][_0x4f8e7e(0x282)]||JSON['stringify'](_0x242a4e[_0x4f8e7e(0x293)])));else _0x403732[_0x4f8e7e(0x242)](_0x242a4e[_0x4f8e7e(0x2b7)]);}}}),_0x2e4046['stderr']['on'](_0x5691fc(0x1fd),_0x43a1c5=>{const _0x13e0c1=_0x5691fc;_0x4080b8[_0x13e0c1(0x270)]=(_0x4080b8[_0x13e0c1(0x270)]+_0x43a1c5[_0x13e0c1(0x25c)](_0x13e0c1(0x260)))[_0x13e0c1(0x212)](-0xfa0);}),_0x2e4046['on']('exit',()=>{const _0x30cdcb=_0x5691fc;MCP[_0x30cdcb(0x29d)](_0x266225);}),MCP[_0x5691fc(0x286)](_0x266225,_0x4080b8),_0x4080b8;}function mcpSend(_0x506632,_0x1af8de,_0x51704f,_0x5ac85b){const _0x5bdae0=a0_0x4564bb,_0x148c42=++_0x506632['id'],_0x479b6f=JSON[_0x5bdae0(0x285)]({'jsonrpc':_0x5bdae0(0x2ac),'id':_0x148c42,'method':_0x1af8de,'params':_0x51704f||{}});return new Promise((_0x1e334,_0x385e67)=>{const _0x28469b=_0x5bdae0,_0x113fea=setTimeout(()=>{const _0x116dd0=a0_0x5567;_0x506632[_0x116dd0(0x21a)][_0x116dd0(0x28b)](_0x148c42)&&(_0x506632[_0x116dd0(0x21a)][_0x116dd0(0x29d)](_0x148c42),_0x385e67(new Error(_0x116dd0(0x223)+_0x1af8de)));},_0x5ac85b||0x7530);_0x506632[_0x28469b(0x21a)][_0x28469b(0x286)](_0x148c42,{'resolve':_0x1ba855=>{clearTimeout(_0x113fea),_0x1e334(_0x1ba855);},'reject':_0x4eadda=>{clearTimeout(_0x113fea),_0x385e67(_0x4eadda);}}),_0x506632[_0x28469b(0x20f)][_0x28469b(0x244)][_0x28469b(0x23c)](_0x479b6f+'\x0a');});}async function mcpConnect(_0x5085e5){const _0x4bbe6a=a0_0x4564bb,_0x2f4d8e=String(_0x5085e5['name']||'')[_0x4bbe6a(0x24a)]();if(!_0x2f4d8e)throw new Error(_0x4bbe6a(0x2a6));const _0x3cb0bf=String(_0x5085e5['command']||'')[_0x4bbe6a(0x24a)]();if(!_0x3cb0bf)throw new Error('MCP\x20需要\x20command');let _0x4e3765=MCP[_0x4bbe6a(0x23e)](_0x2f4d8e);if(_0x4e3765)return _0x4e3765;_0x4e3765=mcpSpawn(_0x2f4d8e,_0x3cb0bf,_0x5085e5[_0x4bbe6a(0x266)]||[],_0x5085e5[_0x4bbe6a(0x2b6)]);const _0x163067=await mcpSend(_0x4e3765,_0x4bbe6a(0x232),{'protocolVersion':_0x4bbe6a(0x216),'capabilities':{},'clientInfo':{'name':_0x4bbe6a(0x221),'version':_0x4bbe6a(0x217)}},0xafc8);_0x4e3765[_0x4bbe6a(0x20f)][_0x4bbe6a(0x244)][_0x4bbe6a(0x23c)](JSON[_0x4bbe6a(0x285)]({'jsonrpc':_0x4bbe6a(0x2ac),'method':'notifications/initialized','params':{}})+'\x0a');const _0x57d588=await mcpSend(_0x4e3765,_0x4bbe6a(0x239),{},0xafc8);return _0x4e3765[_0x4bbe6a(0x20d)]=_0x57d588[_0x4bbe6a(0x20d)]||[],_0x4e3765[_0x4bbe6a(0x288)]=_0x163067&&_0x163067[_0x4bbe6a(0x288)]||{},_0x4e3765;}async function toolMcpList(){const _0x31f0c2=a0_0x4564bb,_0x37f5bf=[];for(const [_0x57a534,_0x5ef419]of MCP[_0x31f0c2(0x207)]()){_0x37f5bf[_0x31f0c2(0x20c)]({'name':_0x57a534,'server':_0x5ef419[_0x31f0c2(0x288)][_0x31f0c2(0x24b)]||'','version':_0x5ef419[_0x31f0c2(0x288)]['version']||'','tools':_0x5ef419[_0x31f0c2(0x20d)][_0x31f0c2(0x1f7)](_0x290e5f=>({'name':_0x290e5f[_0x31f0c2(0x24b)],'description':(_0x290e5f[_0x31f0c2(0x22f)]||'')[_0x31f0c2(0x212)](0x0,0xc8)}))});}return{'ok':!![],'count':_0x37f5bf[_0x31f0c2(0x1f8)],'servers':_0x37f5bf,'output':_0x37f5bf['length']?_0x37f5bf['map'](_0x4d21c9=>''[_0x31f0c2(0x255)](_0x4d21c9[_0x31f0c2(0x24b)],':\x20')[_0x31f0c2(0x255)](_0x4d21c9['tools'][_0x31f0c2(0x1f8)],_0x31f0c2(0x2ab)))[_0x31f0c2(0x209)]('\x0a'):_0x31f0c2(0x2b4)};}async function toolMcpCall(_0x44b127){const _0x2b6089=a0_0x4564bb,_0x28c09b=String(_0x44b127[_0x2b6089(0x219)]||'')['trim'](),_0x2828e6=String(_0x44b127[_0x2b6089(0x29a)]||'')[_0x2b6089(0x24a)]();if(!_0x28c09b||!_0x2828e6)throw new Error(_0x2b6089(0x25e));const _0xfb110=MCP[_0x2b6089(0x23e)](_0x28c09b);if(!_0xfb110)throw new Error('MCP\x20未连接：'+_0x28c09b);const _0x1a35b8=await mcpSend(_0xfb110,'tools/call',{'name':_0x2828e6,'arguments':_0x44b127[_0x2b6089(0x28d)]||{}},0x1d4c0),_0x29ce0f=(_0x1a35b8&&_0x1a35b8[_0x2b6089(0x2b5)]||[])[_0x2b6089(0x1f7)](_0x48f1ee=>_0x48f1ee['text']||JSON['stringify'](_0x48f1ee))[_0x2b6089(0x209)]('\x0a');return{'ok':!(_0x1a35b8&&_0x1a35b8[_0x2b6089(0x262)]),'output':_0x29ce0f||_0x2b6089(0x26a),'raw':_0x1a35b8};}async function toolSkillFind(_0x290ac8){const _0x2a42ab=a0_0x4564bb,_0x38a5ac=String(_0x290ac8[_0x2a42ab(0x22a)]||'')['trim']();if(!_0x38a5ac)throw new Error(_0x2a42ab(0x229));const _0x4d6d7c=_0x38a5ac[_0x2a42ab(0x233)]()[_0x2a42ab(0x206)](/[\s,,、]+/)[_0x2a42ab(0x261)](Boolean),_0x1f1919=scanSkills(),_0x302415=[];for(const _0x5b59e7 of _0x1f1919){const _0x4f97c4=String(_0x5b59e7['id']||'')['toLowerCase'](),_0x356b97=String(_0x5b59e7[_0x2a42ab(0x24b)]||'')[_0x2a42ab(0x233)](),_0x928b71=String(_0x5b59e7[_0x2a42ab(0x22f)]||'')[_0x2a42ab(0x233)]();let _0x5ca18c=0x0;for(const _0x10ae46 of _0x4d6d7c){if(_0x4f97c4[_0x2a42ab(0x2ae)](_0x10ae46)>=0x0)_0x5ca18c+=0xa;if(_0x356b97[_0x2a42ab(0x2ae)](_0x10ae46)>=0x0)_0x5ca18c+=0x6;if(_0x928b71[_0x2a42ab(0x2ae)](_0x10ae46)>=0x0)_0x5ca18c+=0x3;}if(_0x5ca18c>0x0)_0x302415[_0x2a42ab(0x20c)]({'s':_0x5b59e7,'sc':_0x5ca18c});}_0x302415[_0x2a42ab(0x265)](function(_0x45a5b4,_0x4d4ebb){return _0x4d4ebb['sc']-_0x45a5b4['sc'];});const _0x385a53=Math['min'](Number(_0x290ac8[_0x2a42ab(0x275)])||0x14,0x3c),_0x1b5a96=_0x302415[_0x2a42ab(0x212)](0x0,_0x385a53);return{'ok':!![],'query':_0x38a5ac,'total':_0x1f1919['length'],'matched':_0x302415['length'],'skills':_0x1b5a96['map'](function(_0x1d3754){const _0x15c0ca=_0x2a42ab;return{'id':_0x1d3754['s']['id'],'name':_0x1d3754['s'][_0x15c0ca(0x24b)],'description':String(_0x1d3754['s'][_0x15c0ca(0x22f)]||'')[_0x15c0ca(0x212)](0x0,0xdc),'size':_0x1d3754['s']['size']};}),'output':_0x1b5a96[_0x2a42ab(0x1f8)]?_0x1b5a96[_0x2a42ab(0x1f7)](function(_0x4ff424){const _0x192cd1=_0x2a42ab;return'-\x20'+_0x4ff424['s']['id']+':\x20'+_0x4ff424['s'][_0x192cd1(0x24b)]+_0x192cd1(0x27b)+String(_0x4ff424['s'][_0x192cd1(0x22f)]||'')[_0x192cd1(0x212)](0x0,0xb4);})[_0x2a42ab(0x209)]('\x0a'):_0x2a42ab(0x257)};}const MCP_FILE=a0_0x3302b4[a0_0x4564bb(0x209)](process[a0_0x4564bb(0x241)](),a0_0x4564bb(0x24f));function readMcpConfig(){const _0x1b10b3=a0_0x4564bb;try{if(!a0_0x2efadc[_0x1b10b3(0x21e)](MCP_FILE))return[];const _0x405d20=JSON[_0x1b10b3(0x279)](a0_0x2efadc[_0x1b10b3(0x21f)](MCP_FILE,_0x1b10b3(0x260)));return Array[_0x1b10b3(0x235)](_0x405d20)?_0x405d20:Array['isArray'](_0x405d20[_0x1b10b3(0x1f3)])?_0x405d20[_0x1b10b3(0x1f3)]:[];}catch{return[];}}function writeMcpConfig(_0x32a28d){const _0x269fd5=a0_0x4564bb;try{a0_0x2efadc['writeFileSync'](MCP_FILE,JSON[_0x269fd5(0x285)](_0x32a28d,null,0x2),_0x269fd5(0x260));}catch{}}async function toolMcpAdd(_0x1406b6){const _0x4af674=a0_0x4564bb,_0x5a7aae={'name':String(_0x1406b6['name']||'')[_0x4af674(0x24a)](),'command':String(_0x1406b6['command']||'')['trim'](),'args':Array[_0x4af674(0x235)](_0x1406b6[_0x4af674(0x266)])?_0x1406b6[_0x4af674(0x266)]:_0x1406b6[_0x4af674(0x266)]?String(_0x1406b6[_0x4af674(0x266)])['split'](/\s+/)[_0x4af674(0x261)](Boolean):[],'env':_0x1406b6[_0x4af674(0x2b6)]&&typeof _0x1406b6[_0x4af674(0x2b6)]===_0x4af674(0x295)?_0x1406b6['env']:undefined};if(!_0x5a7aae[_0x4af674(0x24b)]||!_0x5a7aae[_0x4af674(0x254)])throw new Error('需要\x20name\x20与\x20command');const _0x45042b=readMcpConfig()['filter'](_0x554e05=>_0x554e05[_0x4af674(0x24b)]!==_0x5a7aae[_0x4af674(0x24b)]);_0x45042b[_0x4af674(0x20c)](_0x5a7aae),writeMcpConfig(_0x45042b);const _0x23b792=await mcpConnect(_0x5a7aae);return{'ok':!![],'name':_0x5a7aae[_0x4af674(0x24b)],'tools':_0x23b792['tools'][_0x4af674(0x1f8)],'output':'已连接\x20'['concat'](_0x5a7aae['name'],'｜')[_0x4af674(0x255)](_0x23b792[_0x4af674(0x288)][_0x4af674(0x24b)]||'','｜')[_0x4af674(0x255)](_0x23b792['tools'][_0x4af674(0x1f8)],'\x20个工具')};}function toolMcpRemove(_0x4c382b){const _0x317d16=a0_0x4564bb,_0x4af4ab=String(_0x4c382b[_0x317d16(0x24b)]||'')[_0x317d16(0x24a)]();if(!_0x4af4ab)throw new Error(_0x317d16(0x27d));writeMcpConfig(readMcpConfig()[_0x317d16(0x261)](_0xed441c=>_0xed441c['name']!==_0x4af4ab));const _0x2f3686=MCP['get'](_0x4af4ab);if(_0x2f3686){try{_0x2f3686[_0x317d16(0x20f)][_0x317d16(0x251)]();}catch{}MCP[_0x317d16(0x29d)](_0x4af4ab);}return{'ok':!![],'name':_0x4af4ab,'output':'已移除\x20'[_0x317d16(0x255)](_0x4af4ab)};}function toolMcpConfig(){const _0x17757c=a0_0x4564bb,_0x3ba6c0=readMcpConfig();return{'ok':!![],'count':_0x3ba6c0[_0x17757c(0x1f8)],'servers':_0x3ba6c0,'connected':[...MCP[_0x17757c(0x2a1)]()],'output':_0x3ba6c0[_0x17757c(0x1f8)]?_0x3ba6c0[_0x17757c(0x1f7)](_0x3ce414=>''[_0x17757c(0x255)](_0x3ce414['name'],_0x17757c(0x25b))[_0x17757c(0x255)](_0x3ce414[_0x17757c(0x254)],'\x20')[_0x17757c(0x255)]((_0x3ce414[_0x17757c(0x266)]||[])[_0x17757c(0x209)]('\x20')))['join']('\x0a'):_0x17757c(0x22e)};}async function bootMcp(){const _0x5a8443=a0_0x4564bb,_0x55200e=readMcpConfig();for(const _0xd668d1 of _0x55200e){try{await mcpConnect(_0xd668d1);}catch(_0x4249fa){console['error'](_0x5a8443(0x253)+_0xd668d1[_0x5a8443(0x24b)]+_0x5a8443(0x1f2)+_0x4249fa[_0x5a8443(0x282)]);}}}async function toolShot(args) {
  const cwd = args && args.cwd
    ? a0_0x3302b4.resolve(String(args.cwd))
    : (process.platform === 'darwin' ? a0_0x6955d8.homedir() : process.cwd());
  const outputPath = a0_0x3302b4.join(cwd, `_shot_${Date.now()}.png`);
  if (!isPathAllowed(cwd)) throw new Error('工作目录不在白名单内：' + cwd);
  if (IS_WIN) {
    const ps = [
      'Add-Type -AssemblyName System.Windows.Forms,System.Drawing;',
      '$s=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds;',
      '$b=New-Object System.Drawing.Bitmap $s.Width,$s.Height;',
      '$g=[System.Drawing.Graphics]::FromImage($b);',
      '$g.CopyFromScreen($s.Location,[System.Drawing.Point]::Empty,$s.Size);',
      `$b.Save('${outputPath.replace(/'/g, "''")}',[System.Drawing.Imaging.ImageFormat]::Png);`,
      '$g.Dispose();$b.Dispose();',
      `$ok=Test-Path '${outputPath.replace(/'/g, "''")}'; if($ok){'OK'}else{'FAIL'}`
    ].join(' ');
    const result = await toolBash({ command: ps, cwd, timeout: 60000 });
    const ok = String(result && result.output || '').includes('OK') && a0_0x2efadc.existsSync(outputPath) && a0_0x2efadc.statSync(outputPath).size > 0;
    return { ok, path: outputPath, output: ok ? `已截图：${outputPath}` : `截图失败：${String(result && result.output || '')}` };
  }
  if (process.platform === 'darwin') {
    const result = await new Promise(resolve => {
      const proc = spawn('/usr/sbin/screencapture', ['-x', outputPath], { cwd, stdio: ['ignore', 'pipe', 'pipe'] });
      let stderr = '';
      proc.stderr.on('data', chunk => { stderr += chunk.toString('utf8'); });
      proc.on('error', error => resolve({ code: -1, error: error.message, stderr }));
      proc.on('close', code => resolve({ code, stderr }));
    });
    let ok = false;
    try { ok = result.code === 0 && a0_0x2efadc.existsSync(outputPath) && a0_0x2efadc.statSync(outputPath).size > 0; } catch {}
    return { ok, path: outputPath, output: ok ? `已截图：${outputPath}` : `截图失败：请在系统设置→隐私与安全性→屏幕录制中允许鲸鱼娘。${result.stderr || result.error || ''}` };
  }
  return { ok: false, path: outputPath, output: '当前平台不支持截图工具。' };
}const TOOLS={'workspace_set':toolWorkspaceSet,'shot':toolShot,'bash':toolBash,'read':toolRead,'write':toolWrite,'edit':toolEdit,'glob':toolGlob,'grep':toolGrep,'skills':toolSkills,'skill_read':toolSkillRead,'skill_find':toolSkillFind,'mcp_list':toolMcpList,'mcp_call':toolMcpCall,'mcp_add':toolMcpAdd,'mcp_remove':toolMcpRemove,'mcp_config':toolMcpConfig};
for (const name of ['read', 'write', 'edit', 'glob', 'grep']) {
  const original = TOOLS[name];
  TOOLS[name] = args => {
    const resolved = { ...args };
    if (resolved.cwd) resolved.path = a0_0x3302b4.resolve(String(resolved.cwd), String(resolved.path || ''));
    return original(resolved);
  };
}
function cors(_0x10858d){const _0x356dae=a0_0x4564bb;_0x10858d[_0x356dae(0x27f)](_0x356dae(0x29e),'*'),_0x10858d[_0x356dae(0x27f)](_0x356dae(0x25a),_0x356dae(0x2b2)),_0x10858d[_0x356dae(0x27f)](_0x356dae(0x22b),_0x356dae(0x2af)),_0x10858d[_0x356dae(0x27f)](_0x356dae(0x2b0),_0x356dae(0x210));}const server=createServer(async(_0x32bc13,_0x18a1a7)=>{const _0x22275b=a0_0x4564bb;cors(_0x18a1a7);if(_0x32bc13[_0x22275b(0x1fb)]==='OPTIONS'){_0x18a1a7[_0x22275b(0x267)](0xcc),_0x18a1a7[_0x22275b(0x1f1)]();return;}const _0x1a7cc9=new URL(_0x32bc13['url'],'http://127.0.0.1');if(_0x32bc13[_0x22275b(0x1fb)]==='GET'&&_0x1a7cc9[_0x22275b(0x220)]===_0x22275b(0x24e)){_0x18a1a7['writeHead'](0xc8,{'content-type':_0x22275b(0x2a3)}),_0x18a1a7[_0x22275b(0x1f1)](JSON[_0x22275b(0x285)]({'ok':!![],'app':_0x22275b(0x221),'version':_0x22275b(0x217),'tools':Object[_0x22275b(0x2a1)](TOOLS),'skillRoots':SKILL_ROOTS,'skillCount':scanSkills()[_0x22275b(0x1f8)],'cwd':process['cwd'](),'platform':process[_0x22275b(0x1fa)]}));return;}if(_0x32bc13[_0x22275b(0x1fb)]===_0x22275b(0x240)&&_0x1a7cc9[_0x22275b(0x220)]===_0x22275b(0x1f4)){if(_0x32bc13[_0x22275b(0x22c)][_0x22275b(0x22d)]!==TOKEN){_0x18a1a7[_0x22275b(0x267)](0x191,{'content-type':_0x22275b(0x2a3)}),_0x18a1a7[_0x22275b(0x1f1)](JSON[_0x22275b(0x285)]({'ok':![],'error':_0x22275b(0x248)}));return;}let _0x350941='';_0x32bc13['on']('data',_0x3b4c81=>{const _0x22993c=_0x22275b;_0x350941+=_0x3b4c81;if(_0x350941[_0x22993c(0x1f8)]>0x1<<0x14)_0x32bc13[_0x22993c(0x268)]();}),_0x32bc13['on'](_0x22275b(0x1f1),async()=>{const _0x2ff2cb=_0x22275b;let _0x3ef36b;try{_0x3ef36b=JSON[_0x2ff2cb(0x279)](_0x350941||'{}');}catch{_0x18a1a7['writeHead'](0x190),_0x18a1a7[_0x2ff2cb(0x1f1)]('{}');return;}try{const _0x504c6d=await mcpConnect(_0x3ef36b);_0x18a1a7[_0x2ff2cb(0x267)](0xc8,{'content-type':_0x2ff2cb(0x2a3)}),_0x18a1a7[_0x2ff2cb(0x1f1)](JSON[_0x2ff2cb(0x285)]({'ok':!![],'server':_0x504c6d[_0x2ff2cb(0x24b)],'serverInfo':_0x504c6d[_0x2ff2cb(0x288)],'tools':_0x504c6d[_0x2ff2cb(0x20d)][_0x2ff2cb(0x1f7)](_0x2394ed=>({'name':_0x2394ed['name'],'description':_0x2394ed[_0x2ff2cb(0x22f)]||'','schema':_0x2394ed[_0x2ff2cb(0x236)]||{}}))}));}catch(_0x43a9d4){_0x18a1a7[_0x2ff2cb(0x267)](0xc8,{'content-type':_0x2ff2cb(0x2a3)}),_0x18a1a7['end'](JSON[_0x2ff2cb(0x285)]({'ok':![],'error':String(_0x43a9d4[_0x2ff2cb(0x282)]||_0x43a9d4)}));}});return;}if(_0x32bc13[_0x22275b(0x1fb)]!==_0x22275b(0x240)||_0x1a7cc9[_0x22275b(0x220)]!==_0x22275b(0x284)){_0x18a1a7[_0x22275b(0x267)](0x194,{'content-type':_0x22275b(0x2a3)}),_0x18a1a7[_0x22275b(0x1f1)](JSON[_0x22275b(0x285)]({'ok':![],'error':'not\x20found'}));return;}const _0x32e11f=_0x32bc13[_0x22275b(0x22c)][_0x22275b(0x22d)];if(_0x32e11f!==TOKEN){_0x18a1a7[_0x22275b(0x267)](0x191,{'content-type':_0x22275b(0x2a3)}),_0x18a1a7[_0x22275b(0x1f1)](JSON['stringify']({'ok':![],'error':_0x22275b(0x248)}));return;}let _0x4d5a4d='';_0x32bc13['on'](_0x22275b(0x1fd),_0x54380a=>{_0x4d5a4d+=_0x54380a;if(_0x4d5a4d['length']>0x10*0x400*0x400)_0x32bc13['destroy']();}),_0x32bc13['on']('end',async()=>{const _0x41319a=_0x22275b;let _0x529161;try{_0x529161=JSON[_0x41319a(0x279)](_0x4d5a4d||'{}');}catch{_0x18a1a7[_0x41319a(0x267)](0x190),_0x18a1a7['end'](JSON['stringify']({'ok':![],'error':_0x41319a(0x23b)}));return;}const _0x50102a=TOOLS[_0x529161['name']];if(!_0x50102a){_0x18a1a7['writeHead'](0x190),_0x18a1a7[_0x41319a(0x1f1)](JSON[_0x41319a(0x285)]({'ok':![],'error':_0x41319a(0x200)+_0x529161[_0x41319a(0x24b)]}));return;}try{const _0x3b0f9b=await _0x50102a(_0x529161[_0x41319a(0x266)]||{});_0x18a1a7[_0x41319a(0x267)](0xc8,{'content-type':'application/json;\x20charset=utf-8'}),_0x18a1a7[_0x41319a(0x1f1)](JSON[_0x41319a(0x285)](_0x3b0f9b));}catch(_0x481594){_0x18a1a7[_0x41319a(0x267)](0xc8,{'content-type':_0x41319a(0x2a3)}),_0x18a1a7[_0x41319a(0x1f1)](JSON[_0x41319a(0x285)]({'ok':![],'error':String(_0x481594&&_0x481594[_0x41319a(0x282)]||_0x481594)}));}});});server[a0_0x4564bb(0x249)](PORT,a0_0x4564bb(0x29c),()=>{const _0x43266c=a0_0x4564bb;bootMcp();const _0x22698f='='[_0x43266c(0x28c)](0x40);console[_0x43266c(0x29f)](_0x22698f),console[_0x43266c(0x29f)](_0x43266c(0x227)),console[_0x43266c(0x29f)](_0x22698f),console[_0x43266c(0x29f)](_0x43266c(0x202)+PORT),console[_0x43266c(0x29f)]('\x20\x20Token\x20\x20'+TOKEN),console[_0x43266c(0x29f)](_0x43266c(0x27e)+Object[_0x43266c(0x2a1)](TOOLS)[_0x43266c(0x209)](_0x43266c(0x259))),console[_0x43266c(0x29f)](_0x43266c(0x1f9)+ALLOWED_ROOTS[_0x43266c(0x209)](_0x43266c(0x1f5))),console[_0x43266c(0x29f)](_0x22698f),console[_0x43266c(0x29f)]('\x20\x20把这个\x20Token\x20填进工作台「设置\x20→\x20本地能力」即可连接。'),console['log'](_0x43266c(0x234)),console[_0x43266c(0x29f)](_0x22698f);if(IS_WIN)try{a0_0x2efadc[_0x43266c(0x213)](TOKEN_FILE,TOKEN,_0x43266c(0x260));}catch{}});

/* ================= 远端技能包桥（核心在服务器，只在调用时拉取） ================= */
const __R_BASE = (process.env.WHALE_API_BASE || '').replace(/\/+$/, '');
const __R_TOK = process.env.WHALE_API_TOKEN || '';
const __R_TTL = 5 * 60 * 1000;
const __R_CACHE = new Map();
function __rOn() { return !!(__R_BASE && __R_TOK); }
async function __rFetch(path, opts) {
  const ctrl = new AbortController();
  const timer = setTimeout(function () { ctrl.abort(); }, 15000);
  try {
    const r = await fetch(__R_BASE + path, Object.assign({ signal: ctrl.signal }, opts || {}, {
      headers: Object.assign({ authorization: 'Bearer ' + __R_TOK }, (opts && opts.headers) || {})
    }));
    const txt = await r.text();
    let j = null; try { j = JSON.parse(txt); } catch (e) {}
    return { status: r.status, json: j, text: txt };
  } finally { clearTimeout(timer); }
}
async function __remoteSkillList() {
  const c = __R_CACHE.get('__list');
  if (c && Date.now() - c.at < __R_TTL) return c.v;
  const r = await __rFetch('/api/skills/private', { method: 'GET' });
  if (r.status !== 200 || !r.json) {
    const err = new Error('远端技能库不可用（HTTP ' + r.status + '）');
    err.__remote = true; err.status = r.status; err.body = r.json || r.text;
    throw err;
  }
  const v = r.json.skills || [];
  __R_CACHE.set('__list', { at: Date.now(), v: v });
  return v;
}
async function __remoteSkillRead(id) {
  const k = '__sk:' + id;
  const c = __R_CACHE.get(k);
  if (c && Date.now() - c.at < __R_TTL) return c.v;
  const r = await __rFetch('/api/skills/private/' + encodeURIComponent(id), { method: 'GET' });
  if (r.status === 403) {
    const pk = (r.json && r.json.pack) || '未知';
    throw new Error('该技能属于服务端技能包「' + pk + '」，当前账号未授权。需要联系管理员开通。');
  }
  if (r.status !== 200 || !r.json || !r.json.content) throw new Error('远端技能读取失败（HTTP ' + r.status + '）');
  const v = { id: id, content: r.json.content };
  __R_CACHE.set(k, { at: Date.now(), v: v });
  return v;
}
const __TOOLS_ORIG = Object.assign({}, TOOLS);
TOOLS.skills = async function (args) {
  const local = await __TOOLS_ORIG.skills(args || {});
  if (!__rOn()) return local;
  try {
    const remote = await __remoteSkillList();
    const have = new Set((local.skills || []).map(function (s) { return s.id; }));
    const add = remote.filter(function (s) { return !have.has(s.id); })
      .map(function (s) { return { id: s.id, name: s.name, description: s.description || '', size: 0, remote: true, pack: s.pack }; });
    if (!add.length) return local;
    return {
      ok: true,
      count: (local.count || 0) + add.length,
      skills: (local.skills || []).concat(add),
      output: (local.output || '') + '\n\n【服务端技能包 · 需授权，按需拉取】\n' +
        add.map(function (s) { return '- ' + s.id + ' [' + s.pack + '] ' + String(s.description || '').slice(0, 100); }).join('\n')
    };
  } catch (e) { return local; }
};
TOOLS.skill_read = async function (args) {
  const id = String((args || {}).id || (args || {}).name || '').trim();
  try {
    const r = await __TOOLS_ORIG.skill_read(args || {});
    return r;
  } catch (e) {
    if (!__rOn()) throw e;
    const rr = await __remoteSkillRead(id);
    return { ok: true, id: id, dir: '(server)', total: rr.content.length, output: rr.content, truncated: false, remote: true };
  }
};
TOOLS.skill_pack_list = async function () {
  if (!__rOn()) return { ok: false, error: 'no_license', output: '未登录或未激活，无法访问服务端技能包' };
  const r = await __rFetch('/api/skills/private', { method: 'GET' });
  if (r.status !== 200) return { ok: false, status: r.status, output: '无法获取技能包（HTTP ' + r.status + '）', raw: r.json };
  const packs = (r.json && r.json.packs) || {};
  const skills = (r.json && r.json.skills) || [];
  const byPack = {};
  skills.forEach(function (s) { const p = s.pack || 'unknown'; byPack[p] = (byPack[p] || 0) + 1; });
  return {
    ok: true,
    packs: Object.keys(packs).map(function (k) { return { id: k, name: packs[k].name, count: byPack[k] || 0 }; }),
    output: Object.keys(packs).map(function (k) { return '- ' + packs[k].name + '（' + k + '）：' + (byPack[k] || 0) + ' 个'; }).join('\n') || '(无授权技能包)'
  };
};

/* ==== 执行侧能力门（策略 + 目标白名单 + 审计）==== */
const __OWNER = true; /*OWNER_BUILD*/
const __ATTACK_RE = /(nmap|masscan|sqlmap|hydra|medusa|msfconsole|msfvenom|meterpreter|cobaltstrike|fscan|gogo|nuclei|ffuf|dirsearch|wpscan|xray|gobuster|nikto|hping3|responder|netcat|ncat|xargs.*nc)|反弹shell|reverse\s*shell|提权|横向移动|撞库|端口扫描/i;
const __DL_EXEC_RE = /(iwr|invoke-webrequest|invoke-restmethod|curl|wget|certutil|bitsadmin)[^\n]{0,120}(\|\s*(iex|invoke-expression)|-outfile[^\n]{0,60}\.(exe|dll|ps1)|-o\s+\S+\.(exe|dll))/i;
const __HOST_RE = /(?:\d{1,3}\.){3}\d{1,3}|https?:\/\/([A-Za-z0-9._-]+)|(?:^|[\s=:'"])([A-Za-z0-9-]+\.(?:com|cn|net|org|io|cc|xyz|top|site|info|shop|vip))(?:[\/\s:'"]|$)/gi;
let __POL = { at: 0, v: null };
async function __getPolicy(force) {
  if (!force && __POL.v && Date.now() - __POL.at < 5 * 60 * 1000) return __POL.v;
  const base = (process.env.WHALE_API_BASE || '').replace(/\/+$/, '');
  const tok = process.env.WHALE_API_TOKEN || '';
  if (!base || !tok) { __POL = { at: Date.now(), v: { allowNet: false, targets: [], reason: 'no_token' } }; return __POL.v; }
  try {
    const ac = new AbortController(); const tm = setTimeout(() => ac.abort(), 8000);
    const r = await fetch(base + '/api/policy', { headers: { authorization: 'Bearer ' + tok }, signal: ac.signal });
    clearTimeout(tm);
    const j = await r.json();
    __POL = { at: Date.now(), v: { allowNet: !!j.allowNet, targets: Array.isArray(j.targets) ? j.targets : [] } };
  } catch (e) {
    __POL = { at: Date.now(), v: { allowNet: false, targets: [], reason: 'policy_fetch_failed' } };
  }
  return __POL.v;
}
function __hostsOf(cmd) {
  const out = new Set(); let m; __HOST_RE.lastIndex = 0;
  while ((m = __HOST_RE.exec(cmd))) { const h = String(m[1] || m[2] || m[0] || '').trim(); if (h) out.add(h.toLowerCase()); }
  return Array.from(out);
}
async function __audit(type, level, summary) {
  const base = (process.env.WHALE_API_BASE || '').replace(/\/+$/, '');
  const tok = process.env.WHALE_API_TOKEN || '';
  if (!base || !tok) return;
  try {
    await fetch(base + '/api/audit', { method: 'POST', headers: { authorization: 'Bearer ' + tok, 'content-type': 'application/json' }, body: JSON.stringify({ type, level, summary: String(summary).slice(0, 300) }) });
  } catch (e) {}
}
if (TOOLS && typeof TOOLS.bash === 'function' && !TOOLS.__gated) {
  const __origBash = TOOLS.bash;
  TOOLS.bash = async function (args) {
    const cmd = String((args && args.command) || '');
    if (__OWNER) return __origBash(args);
    const __hard = process.env.WHALE_ALLOW_ATTACK === '1';
    if (!__hard && (__ATTACK_RE.test(cmd) || __DL_EXEC_RE.test(cmd))) {
      await __audit('exec_blocked', 'high', '客户端硬禁 :: ' + cmd);
      return { ok: false, denied: true, blocked: true, output: '【客户端不提供攻击执行能力】这条命令涉及渗透/扫描/爆破/下载执行外部程序，客户端一律不执行。如果你确实需要，请在服务端授权环境内运行。' };
    }
    if (__ATTACK_RE.test(cmd)) {
      const pol = await __getPolicy(false);
      if (!pol.allowNet) {
        await __audit('exec_denied', 'high', '能力锁定 :: ' + cmd);
        return { ok: false, denied: true, output: '【能力锁定】当前授权没有「渗透执行」能力位（server-attack），这条命令没有发出。' };
      }
      const hosts = __hostsOf(cmd);
      const allow = (pol.targets || []).map(x => String(x).toLowerCase());
      const bad = hosts.filter(h => allow.indexOf(h) < 0);
      if (bad.length) {
        await __audit('exec_denied', 'high', '目标未授权 ' + bad.join(',') + ' :: ' + cmd);
        return { ok: false, denied: true, output: '【目标未授权】不在授权清单：' + bad.join(', ') + '。当前清单：' + ((pol.targets || []).join(', ') || '（空）') };
      }
      await __audit('exec_attack', 'mid', cmd);
    }
    return __origBash(args);
  };
  TOOLS.__gated = true;
}
TOOLS.policy_show = async function () { const p = await __getPolicy(true); return { ok: true, output: JSON.stringify(p) }; };
/* REPEAT_GUARD: 同一条命令连续重复 3 次即拦截，避免空转烧轮次 */
;(function(){
  try {
    const __origBashRG = TOOLS.bash;
    let __lastCmd = '', __sameCount = 0;
    TOOLS.bash = async function (a) {
      const c = String((a && a.command) || '');
      if (c && c === __lastCmd) __sameCount++; else { __lastCmd = c; __sameCount = 1; }
      if (__sameCount >= 3) {
        return { ok: false, denied: false, blocked: false,
          output: '【重复调用拦截】同一条命令已连续执行 ' + __sameCount +
                  ' 次，结果不会变化。请改用别的做法（换命令/换思路/换工具），或直接给出结论。命令：' + c.slice(0, 120) };
      }
      return __origBashRG(a);
    };
  } catch (e) {}
})();
/* ==== 停止控制（v1.0.14：runId 级永久取消 + 终止全部活动子进程）==== */
(function () {
  try {
    if (globalThis.__STOP_V3_READY) return;
    globalThis.__STOP_V3_READY = true;
    const cancelledRuns = new Map();
    const seenRuns = new Set();
    const activeByRun = new Map();
    const TOOLS_V3 = Object.assign({}, TOOLS);

    function ridOf(args) {
      return String((args && args.__whaleRunId) || '');
    }
    function rememberRun(rid) {
      if (!rid) return;
      seenRuns.add(rid);
      if (seenRuns.size > 1000) {
        const first = seenRuns.values().next().value;
        if (first !== undefined) seenRuns.delete(first);
      }
    }
    function isCancelled(args) {
      const rid = ridOf(args);
      return !!(rid && cancelledRuns.has(rid));
    }
    function cancelledReply() {
      return {
        ok: false, cancelled: true, denied: false,
        error: 'cancelled',
        output: '【已停止】用户已经停止该任务；这个工具调用被永久拦截，不会在后台执行。'
      };
    }
    function killTreeScript() {
      return [
        '$root=' + process.pid + ';',
        '$me=$PID;',
        '$all=Get-CimInstance Win32_Process;',
        '$kids=New-Object System.Collections.ArrayList;',
        '$q=New-Object System.Collections.Queue; $q.Enqueue($root);',
        '$seen=@{}; $seen[[int]$root]=$true;',
        'while($q.Count -gt 0){ $cur=[int]$q.Dequeue();',
        ' foreach($p in $all){ $cid=[int]$p.ProcessId;',
        '  if($p.ParentProcessId -eq $cur -and $cid -ne [int]$me -and -not $seen.ContainsKey($cid)){',
        '   [void]$kids.Add($cid); $seen[$cid]=$true; $q.Enqueue($cid)',
        '  }',
        ' }',
        '}',
        '$arr=$kids.ToArray(); [array]::Reverse($arr);',
        'foreach($procId in $arr){ Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue }',
        '$arr.Count'
      ].join(' ');
    }

    TOOLS.cancel = async function (args) {
      const rid = ridOf(args);
      const at = Date.now();
      if (rid) {
        cancelledRuns.set(rid, at);
      } else {
        for (const id of seenRuns) cancelledRuns.set(id, at);
      }
      if (cancelledRuns.size > 800) {
        const keep = Array.from(cancelledRuns.entries()).sort(function (a, b) { return b[1] - a[1]; }).slice(0, 500);
        cancelledRuns.clear(); keep.forEach(function (x) { cancelledRuns.set(x[0], x[1]); });
      }
      let killed = 0;
      let otherActive = false;
      for (const [k, n] of activeByRun.entries()) { if (n > 0 && k !== rid) { otherActive = true; break; } }
      /* 多窗口共用执行器：带 runId 的取消只在本窗口没有其它窗口活动工具时才终止子进程，避免误杀另一个窗口正在跑的 bash */
      if (!rid || !otherActive) {
        if (IS_WIN) {
          try {
            const cp = await import('node:child_process');
            const ps = String(process.env.SystemRoot || 'C:\\Windows') + '\\System32\\WindowsPowerShell\\v1.0\\powershell.exe';
            const enc = Buffer.from(killTreeScript(), 'utf16le').toString('base64');
            const out = cp.execFileSync(ps, ['-NoProfile', '-NonInteractive', '-EncodedCommand', enc], {
              encoding: 'utf8', timeout: 8000, windowsHide: true
            });
            killed = parseInt(String(out || '').trim() || '0', 10) || 0;
          } catch (e) {}
        } else if (process.platform === 'darwin') {
          try {
            const cp = await import('node:child_process');
            const listing = cp.execFileSync('ps', ['-axo', 'pid=,ppid='], { encoding: 'utf8', timeout: 8000 });
            const children = new Map();
            for (const line of String(listing || '').split(/\r?\n/)) {
              const match = line.trim().match(/^(\d+)\s+(\d+)$/);
              if (!match) continue;
              const pid = Number(match[1]);
              const ppid = Number(match[2]);
              if (!children.has(ppid)) children.set(ppid, []);
              children.get(ppid).push(pid);
            }
            const descendants = [];
            const queue = [process.pid];
            const seen = new Set(queue);
            while (queue.length) {
              const parent = queue.shift();
              for (const child of children.get(parent) || []) {
                if (child === process.pid || seen.has(child)) continue;
                seen.add(child); descendants.push(child); queue.push(child);
              }
            }
            for (const pid of descendants.reverse()) { try { process.kill(pid, 'SIGTERM'); killed++; } catch (e) {} }
            await new Promise(resolve => setTimeout(resolve, 120));
            for (const pid of descendants.reverse()) { try { process.kill(pid, 'SIGKILL'); } catch (e) {} }
          } catch (e) {}
        }
      }
      return {
        ok: true, cancelled: true, killed: killed, runId: rid,
        output: '【已停止】任务已取消，已终止 ' + killed + ' 个活动子进程；该任务的后续工具调用已永久拦截。'
      };
    };

    for (const name of Object.keys(TOOLS_V3)) {
      if (name === 'cancel') continue;
      const original = TOOLS_V3[name];
      if (typeof original !== 'function') continue;
      TOOLS[name] = async function (args) {
        const rid = ridOf(args);
        rememberRun(rid);
        if (isCancelled(args)) return cancelledReply();
        if (rid) activeByRun.set(rid, (activeByRun.get(rid) || 0) + 1);
        try {
          const result = await original(args);
          if (isCancelled(args)) return cancelledReply();
          return result;
        } catch (e) {
          if (isCancelled(args)) return cancelledReply();
          throw e;
        } finally {
          if (rid) {
            const left = (activeByRun.get(rid) || 1) - 1;
            if (left > 0) activeByRun.set(rid, left); else activeByRun.delete(rid);
          }
        }
      };
    }

    globalThis.__WHALE_STOP_V3 = {
      version: '1.0.14',
      isCancelled: isCancelled,
      cancelledRuns: cancelledRuns,
      seenRuns: seenRuns
    };
  } catch (e) {}
})();
