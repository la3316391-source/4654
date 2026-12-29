import fs from 'node:fs'
const port = process.argv[2] || '9336'
const outPng = process.argv[3] || 'work/mirror/electron_home.png'
const hash = process.argv[4] || ''
const waitMs = Number(process.argv[5] || 2500)
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json()
const page = targets.find((t) => t.type === 'page')
const ws = new WebSocket(page.webSocketDebuggerUrl)
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej })
let seq = 0
const pending = new Map()
const errors = []
ws.onmessage = (ev) => {
  const msg = JSON.parse(ev.data)
  if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); return }
  if (msg.method === 'Runtime.exceptionThrown') errors.push((msg.params.exceptionDetails.exception?.description || msg.params.exceptionDetails.text || '').slice(0, 300))
  if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') errors.push(msg.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 300))
}
const send = (method, params = {}) => new Promise((resolve) => { const id = ++seq; pending.set(id, resolve); ws.send(JSON.stringify({ id, method, params })) })
const ev = async (expression) => {
  const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
  return r.result?.result?.value ?? JSON.stringify(r.result?.exceptionDetails || r)
}
await send('Runtime.enable')
await send('Page.enable')
if (hash) { await ev(`location.hash = ${JSON.stringify(hash)}`); }
await sleep(waitMs)
const dialogs = await ev(`(() => { const buttons = [...document.querySelectorAll('.el-dialog__headerbtn,.el-message-box__headerbtn,.client-download-launch__close')]; buttons.forEach(b => b.click()); return buttons.length })()`)
if (dialogs) await sleep(600)
console.log('title:', await ev('document.title'))
console.log('hash:', await ev('location.hash'))
console.log('dialogsClosed:', dialogs)
console.log('text:', String(await ev('document.body.innerText')).replace(/\s+/g, ' ').slice(0, 600))
if (errors.length) console.log('errors:', JSON.stringify(errors.slice(0, 8)))
const shot = await send('Page.captureScreenshot', { format: 'png' })
if (shot.result?.data) fs.writeFileSync(outPng, Buffer.from(shot.result.data, 'base64'))
console.log('saved', outPng)
ws.close()
