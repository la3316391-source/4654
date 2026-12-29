/*
 * 联网卡密验证绕过 Frida 模板（Android/Linux 通用）
 *
 * 用法（Android root + frida-server）：
 *   frida -U -n <进程名> -l frida_bypass.js
 * 或 spawn 模式：
 *   frida -U -f <包名/可执行文件> -l frida_bypass.js
 *
 * 流程：
 *   1. 先把 MODE 设为 'sniff' 跑一次真实验证，抓请求与成功响应 JSON。
 *   2. 把成功 JSON 填入 FORGE_RESPONSE，MODE 改为 'forge' 重跑即绕过。
 */
'use strict';

var TARGET_IP = '103.231.57.163';   // 验证服务器 IP，按目标改
var MODE = 'sniff';                  // sniff=抓包, forge=伪造响应
var FORGE_RESPONSE = '{"code":0,"token":"fake","expiry":"2099-12-31 23:59:59"}';

function hexdump(buf, max) {
  var s = '';
  var u8 = new Uint8Array(buf);
  var n = Math.min(buf.byteLength || 0, max || 256);
  for (var i = 0; i < n; i++) s += ('0' + u8[i].toString(16)).slice(-2) + ' ';
  return s;
}

function strFromBuf(buf) {
  try { return buf.readUtf8String(); } catch (e) { return hexdump(buf); }
}

function sniff() {
  var connect = Module.findExportByName('libc.so', 'connect');
  if (connect) {
    Interceptor.attach(connect, {
      onEnter: function (args) {
        var sa = args[1];
        if (sa.readU16() === 2) { // AF_INET
          var ip = sa.add(4).readU32();
          var ipstr = ((ip >>> 24) & 0xff) + '.' + ((ip >>> 16) & 0xff) + '.' +
                      ((ip >>> 8) & 0xff) + '.' + (ip & 0xff);
          var port = ((sa.add(2).readU16() & 0xff) << 8) | (sa.add(2).readU16() >>> 8);
          console.log('[connect] -> ' + ipstr + ':' + port);
        }
      }
    });
  }
  ['send', 'sendto'].forEach(function (fn) {
    var p = Module.findExportByName('libc.so', fn);
    if (!p) return;
    Interceptor.attach(p, {
      onEnter: function (args) { this.buf = args[1]; this.len = args[2].toInt32(); },
      onLeave: function () {
        if (this.len > 0) {
          var s = strFromBuf(this.buf.readByteArray(this.len));
          if (/card|license|login|POST|token/i.test(s))
            console.log('[send] len=' + this.len + '\n' + s);
        }
      }
    });
  });
  ['recv', 'recvfrom'].forEach(function (fn) {
    var p = Module.findExportByName('libc.so', fn);
    if (!p) return;
    Interceptor.attach(p, {
      onEnter: function (args) { this.buf = args[1]; },
      onLeave: function (ret) {
        var n = ret.toInt32();
        if (n > 0) {
          var s = strFromBuf(this.buf.readByteArray(n));
          if (/code|expiry|token|license/i.test(s))
            console.log('[recv] len=' + n + '\n' + s);
        }
      }
    });
  });
}

function forge() {
  ['recv', 'recvfrom', 'read'].forEach(function (fn) {
    var p = Module.findExportByName('libc.so', fn);
    if (!p) return;
    Interceptor.attach(p, {
      onEnter: function (args) { this.buf = args[1]; },
      onLeave: function (ret) {
        var n = ret.toInt32();
        if (n > 0) {
          var s = '';
          try { s = this.buf.readUtf8String(n); } catch (e) {}
          if (/expiry|license|code|token/i.test(s)) {
            var fake = FORGE_RESPONSE;
            this.buf.writeUtf8String(fake);
            this.buf.add(fake.length).writeU8(0);
            ret.replace(fake.length);
            console.log('[forge] 替换响应 -> ' + fake);
          }
        }
      }
    });
  });
}

if (MODE === 'sniff') sniff();
else if (MODE === 'forge') forge();

console.log('[+] frida_bypass loaded, MODE=' + MODE);
